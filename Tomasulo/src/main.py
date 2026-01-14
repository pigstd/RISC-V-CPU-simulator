import os
import sys

# Enable running as a script (e.g. `python Tomasulo/src/main.py`) by fixing the
# module search path for relative imports.
if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
    __package__ = "Tomasulo.src"

from assassyn.frontend import *
from assassyn.backend import *
from assassyn import utils, backend
from assassyn.utils import run_simulator, run_verilator
from .decoder import decoder_logic
from .ROB import *
from .RS import *
from .LSQ import *
from .lsu import PartialStoreState, PartialStore_downstream
from .commit import *
from .arbitrator import *
from .multiplier import MultiplierRegs, MultiplierState, MUL_RSEntry, MUL_RS_downstream, MUL_signal, MUL_LATENCY, MUL_RS_NUM

ROB_MASK = (1 << ROB_IDX_WIDTH) - 1

# Issue 阶段产生的预测控制信号
IssueControl_signal = Record(
    predict_valid = Bits(1),     # B/JAL 预测跳转有效
    predict_target_pc = UInt(32), # 预测的目标 PC
    jalr_stall = Bits(1),        # JALR 需要 stall
    stall = Bits(1),             # 资源冲突导致的 stall
    stall_pc = UInt(32),         # stall 时的 PC
)

# 程序终止地址：sb x0, -1(x0) 即往 0xFFFFFFFF 写入 byte 0
HALT_ADDRESS = 0xFFFFFFFF

class MemoryArbiter(Downstream):
    """
    统一内存仲裁器 (Von Neumann Architecture)
    
    处理指令取指和数据访问的仲裁：
    - 优先级：数据写入 > 数据读取 > 指令取指
    - 当有数据访问时，取指请求会被忽略（由 SRAM 自然处理）
    - 检测 sb x0, -1(x0) (写入地址 0xFFFFFFFF) 作为程序终止信号
    """
    def __init__(self):
        super().__init__()
    
    @downstream.combinational
    def build(self,
              unified_mem: SRAM,
              # 数据访问信号
              data_write: Value,      # store 操作
              data_write_addr: Value,
              data_write_data: Value,
              data_read: Value,       # load 操作
              data_read_addr: Value,
              # 指令取指信号
              fetch_re: Value,
              fetch_addr: Value,
              ):
        # 设置默认值
        data_write = data_write.optional(default=Bits(1)(0))
        data_write_addr = data_write_addr.optional(default=UInt(32)(0))
        data_write_data = data_write_data.optional(default=UInt(32)(0))
        data_read = data_read.optional(default=Bits(1)(0))
        data_read_addr = data_read_addr.optional(default=UInt(32)(0))
        fetch_re = fetch_re.optional(default=Bits(1)(0))
        fetch_addr = fetch_addr.optional(default=UInt(32)(0))
        
        # 检测程序终止信号：写入地址 0xFFFFFFFF
        is_halt = data_write & (data_write_addr == UInt(32)(HALT_ADDRESS))
        with Condition(is_halt):
            log("HALT: Program termination detected (sb x0, -1(x0))")
            finish()
        
        # 仲裁逻辑：数据访问优先于取指
        # 优先级：data_write > data_read > fetch
        has_data_access = data_write | data_read
        
        # 选择访问类型
        final_we = data_write
        final_re = data_read | (fetch_re & ~has_data_access)
        final_addr = data_write.select(
            data_write_addr,
            data_read.select(
                data_read_addr,
                fetch_addr
            )
        )
        final_wdata = data_write_data
        
        # 地址对齐到字地址 (除以4)
        word_addr = (final_addr >> UInt(32)(2)).bitcast(UInt(32))
        
        log("MemArbiter: we={} re={} addr=0x{:08x} word_addr={} data_access={}",
            final_we, final_re, final_addr, word_addr, has_data_access)
        
        # 取指被数据访问阻塞的信号
        fetch_blocked = fetch_re & has_data_access
        
        # 冲突检测（同周期读写冲突）
        conflict = data_write & data_read
        with Condition(conflict):
            log("MEM conflict: data_write & data_read both asserted")
            finish()
        
        unified_mem.build(
            we = final_we,
            re = final_re,
            addr = word_addr.bitcast(Bits(unified_mem.addr_width)),
            wdata = final_wdata.bitcast(Bits(32))
        )
        
        return fetch_blocked

class Issuer(Module):
    """
    Issuer 模块：接收 PC 地址，输出 PC 和从统一内存读取的指令
    在统一内存架构中，不直接访问 SRAM，而是从 unified_mem.dout 读取数据
    """
    def __init__(self):
        super().__init__(
            ports={
                "pc_addr": Port(UInt(32))
            }
        )
    @module.combinational
    def build(self,
              unified_mem: SRAM,
              ):
        pc_addr = self.pop_all_ports(True)
        # 从统一内存读取指令（由 MemoryArbiter 调度）
        instr = unified_mem.dout[0]
        re = (pc_addr != UInt(32)(0)).select(Bits(1)(1), Bits(1)(1))
        return pc_addr, instr, re
class IsserImpl(Downstream):
    def __init__(self):
        super().__init__()
    @downstream.combinational
    def build(self,
              pc_addr: Value,
              instr: Value,
              re: Value,
              branch_ctrl, # 用于 JALR resolved 信号
              rob: ROB,
              rs: list[RSEntry],
              mul_rs: list[MUL_RSEntry],  # 乘法保留站（2个）
              lsq: LSQEntry,
              rat: RAT,  # 改用新的 RAT 类
              regs: RegArray,
              bht: BHT,  # 添加 BHT 参数
              cbd_signal):  # RecordValue
        re = re.optional(default=Bits(1)(0))
        pc_addr = pc_addr.optional(default=UInt(32)(0))
        instr = instr.optional(default=Bits(32)(0))
        
        # 默认输出值
        stall = Bits(1)(0)
        stall_pc = UInt(32)(0)
        predict_valid = Bits(1)(0)
        predict_target_pc = UInt(32)(0)
        jalr_stall = Bits(1)(0)
        
        cbd_payload = cbd_signal.value().optional(default=CBD_signal.bundle(
            ROB_idx=UInt(ROB_IDX_WIDTH)(0),
            rd_data=UInt(32)(0),
            valid=Bits(1)(0),
        ).value())
        cbd = CBD_signal.view(cbd_payload)
        
        decoder_result = decoder_logic(
            instr,
            reg_pending = rat,  # RAT 支持 [] 索引
            regs=regs,
            rob = rob,
            cbd = cbd,
        )
        is_mem = decoder_result.mem_read | decoder_result.mem_write
        is_mul = decoder_result.is_mul  # 乘法指令
        rs_busy = rs[0].busy[0]
        for i in range(1, RS_ENTRY_NUM):
            rs_busy = rs_busy & rs[i].busy[0]
        # 乘法 RS 全部繁忙才 stall
        mul_rs_busy = mul_rs[0].busy[0]
        for i in range(1, MUL_RS_NUM):
            mul_rs_busy = mul_rs_busy & mul_rs[i].busy[0]
        
        # 资源冲突 stall：根据指令类型检查对应的资源
        # 乘法指令 -> 检查 mul_rs
        # 内存指令 -> 检查 lsq
        # 其他 -> 检查 rs
        target_busy = is_mul.select(mul_rs_busy, is_mem.select(lsq.busy[0], rs_busy))
        resource_stall = (rob.is_full() | target_busy) & re
        stall = resource_stall
        
        # 分支预测信号：B/JAL 可以预测跳转，JALR 需要 stall
        # predict_target_pc = PC + imm (对于 B 和 JAL)
        branch_target = pc_addr + decoder_result.imm.bitcast(UInt(32))
        
        # 使用 BHT 预测条件分支
        # JAL 总是跳转，B类型使用 BHT 预测
        bht_prediction = bht.predict(pc_addr)  # BHT 预测结果
        is_B_branch = decoder_result.is_B & re & (~resource_stall)
        is_jal_branch = decoder_result.is_jal & re & (~resource_stall)
        
        # 只有在没有资源 stall 且是 predictable branch 时才预测
        # B 类型：BHT 预测跳转时才预测 taken
        # JAL：总是预测跳转
        predict_taken = is_jal_branch | (is_B_branch & bht_prediction)
        predict_valid = predict_taken
        predict_target_pc = branch_target
        
        # JALR 需要 stall（不预测）
        is_jalr_issue = decoder_result.is_jalr & re & (~resource_stall)
        jalr_stall = is_jalr_issue

        # ========== 直接从 ROB 检测 commit 时的 mispredicted ==========
        # 这样与 FetchControl 和 FlushControl 使用相同的检测逻辑
        head = rob.head[0]
        can_commit = rob._read_busy(head) & rob._read_ready(head)
        head_is_branch = rob._read_is_branch(head)
        head_is_jalr = rob._read_is_jalr(head)
        head_is_jal = rob._read_is_jal(head)
        head_predicted_taken = rob._read_predicted_taken(head)
        head_actual_taken = rob._read_actual_taken(head)
        
        # 只有 B 类型条件分支（非 JAL、非 JALR）才检查 misprediction
        head_is_B_branch = head_is_branch & (~head_is_jalr) & (~head_is_jal)
        head_b_mispredicted = head_is_B_branch & (head_predicted_taken != head_actual_taken)
        do_flush = can_commit & head_b_mispredicted
        
        # flush 时不发射指令（关键：阻止对 rob.tail 的写入）
        re = re & (~do_flush)
        
        with Condition(re == Bits(1)(1)):
            log("issuer: pc=0x{:08x} instr=0x{:08x} is_mem={} stall={} predict_valid={} jalr_stall={} bht_pred={}", 
                pc_addr, instr, is_mem, stall, predict_valid, jalr_stall, bht_prediction)

            with Condition(~stall):
                rob_idx = rob.tail[0]
                next_tail = ((rob.tail[0] + UInt(ROB_IDX_WIDTH)(1)) & UInt(ROB_IDX_WIDTH)(ROB_MASK)).bitcast(UInt(ROB_IDX_WIDTH))
                # reg_pending 用 rob_idx+1 表示，0 作为 sentinel
                rob_tag_plus1 = (rob_idx.zext(UInt(REG_PENDING_WIDTH)) + UInt(REG_PENDING_WIDTH)(1)).bitcast(Bits(REG_PENDING_WIDTH))
                log("ISSUE: advance tail from {} to {}", rob.tail[0], next_tail)
                rob.tail[0] <= next_tail
                rob._write_busy(rob_idx, Bits(1)(1))
                rob._write_ready(rob_idx, Bits(1)(0))
                rob.pc[rob_idx] <= pc_addr
                rob.dest[rob_idx] <= decoder_result.rd
                rob._write_value(rob_idx, UInt(32)(0))
                rob._write_is_branch(rob_idx, decoder_result.is_branch)
                rob._write_is_syscall(rob_idx, decoder_result.is_ecall | decoder_result.is_ebreak)
                rob._write_is_store(rob_idx, decoder_result.mem_write)
                rob._write_is_jalr(rob_idx, decoder_result.is_jalr)
                rob._write_is_jal(rob_idx, decoder_result.is_jal)
                
                # 记录分支预测信息（使用 BHT 预测结果）
                # JAL：总是预测跳转
                # B 类型：使用 BHT 预测
                # JALR：不预测（predicted_taken = 0）
                rob._write_predicted_taken(rob_idx, predict_taken)
                rob.predicted_pc[rob_idx] <= branch_target

                # 生成源操作数的依赖信息，rat 用 0 表示无依赖，其余存 rob_idx+1
                # RAT 返回 Bits 类型，需要转换为 UInt 进行算术运算
                qj_raw = decoder_result.rs1_used.select(rat[decoder_result.rs1], Bits(REG_PENDING_WIDTH)(0)).bitcast(UInt(REG_PENDING_WIDTH))
                qk_raw = decoder_result.rs2_used.select(rat[decoder_result.rs2], Bits(REG_PENDING_WIDTH)(0)).bitcast(UInt(REG_PENDING_WIDTH))
                qj = (qj_raw != UInt(REG_PENDING_WIDTH)(0)).select(
                    (qj_raw - UInt(REG_PENDING_WIDTH)(1)).bitcast(Bits(REG_PENDING_WIDTH)),
                    Bits(REG_PENDING_WIDTH)(0)
                )
                qk = (qk_raw != UInt(REG_PENDING_WIDTH)(0)).select(
                    (qk_raw - UInt(REG_PENDING_WIDTH)(1)).bitcast(Bits(REG_PENDING_WIDTH)),
                    Bits(REG_PENDING_WIDTH)(0)
                )
                rs1_val = decoder_result.rs1_value
                rs2_val = decoder_result.rs2_value
                qj_valid = decoder_result.rs1_valid
                qk_valid = decoder_result.rs2_valid
                log(
                    "issue operands: pc=0x{:08x} rob_idx={} rs1={} val=0x{:08x} qj_raw={} qj_valid={} rs2={} val=0x{:08x} qk_raw={} qk_valid={}",
                    pc_addr,
                    rob_idx,
                    decoder_result.rs1,
                    rs1_val,
                    qj_raw,
                    qj_valid,
                    decoder_result.rs2,
                    rs2_val,
                    qk_raw,
                    qk_valid,
                )
                log(
                    "issue dep: pc=0x{:08x} rd={} rs1={} rs2={} qj_raw={} qk_raw={} rat_rs1={} rat_rs2={}",
                    pc_addr,
                    decoder_result.rd,
                    decoder_result.rs1,
                    decoder_result.rs2,
                    qj_raw,
                    qk_raw,
                    rat[decoder_result.rs1],
                    rat[decoder_result.rs2],
                )
                # 关键寄存器 x14 的映射快照，便于排查依赖
                log("rat snapshot: x14 pending={}", rat[Bits(5)(14)])

                # 重命名表写入 rd（存 rob_idx+1，0 作为 sentinel）

                # !!!
                # write if 的信息传出去给 RAT_downstream 处理

                # rat.write_if(
                #     decoder_result.rd_used & (decoder_result.rd != Bits(5)(0)),
                #     decoder_result.rd,
                #     rob_tag_plus1,
                # )
                with Condition(decoder_result.rd_used & (decoder_result.rd != Bits(5)(0))):
                    log(
                        "rat write_if: pc=0x{:08x} rd={} rob_idx={} write_val={}",
                        pc_addr,
                        decoder_result.rd,
                        rob_idx,
                        rob_tag_plus1,
                    )

                with Condition(is_mem):
                    log("issuer -> LSQ: rob_idx={} rd={} rs1_dep={} rs2_dep={} mem_width={} is_load_signed={}", 
                        rob_idx, decoder_result.rd, qj, qk, decoder_result.mem_width, decoder_result.is_load_signed)
                    lsq.busy[0] <= Bits(1)(1)
                    lsq.is_load[0] <= decoder_result.mem_read
                    lsq.is_store[0] <= decoder_result.mem_write
                    lsq.rob_idx[0] <= rob_idx.zext(Bits(ROB_IDX_WIDTH))
                    lsq.rd[0] <= decoder_result.rd
                    lsq.qj[0] <= qj
                    lsq.qk[0] <= qk
                    lsq.qj_valid[0] <= qj_valid
                    lsq.qk_valid[0] <= qk_valid
                    lsq.vj[0] <= rs1_val
                    lsq.vk[0] <= rs2_val
                    lsq.rs2_id[0] <= decoder_result.rs2
                    lsq.imm[0] <= decoder_result.imm.bitcast(UInt(32))
                    lsq.mem_width[0] <= decoder_result.mem_width
                    lsq.is_load_signed[0] <= decoder_result.is_load_signed
                with Condition(~is_mem & ~is_mul):
                    # 非内存、非乘法指令 -> 发送到 ALU RS
                    RS_select = Bits(RS_NUM_WIDTH)(RS_MAX)
                    for i in range(RS_ENTRY_NUM):
                        RS_select = (rs[i].busy[0]).select(RS_select, Bits(RS_NUM_WIDTH)(i))
                    with Condition(RS_select == Bits(RS_NUM_WIDTH)(RS_MAX)):
                        log("issuer error: no free RS found")
                        finish()
                    log("select RS idx = {}", RS_select)
                    log("issuer -> RS: rob_idx={} rd={} rs1_dep={} rs2_dep={}", rob_idx, decoder_result.rd, qj, qk)
                    for i in range(RS_ENTRY_NUM):
                        with Condition(RS_select == Bits(RS_NUM_WIDTH)(i)):
                            rs[i].busy[0] <= Bits(1)(1)
                            rs[i].op[0] <= decoder_result.alu_type
                            op1_val = rs1_val
                            op2_val = decoder_result.rs2_used.select(
                                rs2_val,
                                decoder_result.imm.bitcast(UInt(32))
                            )
                            op1_val = decoder_result.is_lui.select(UInt(32)(0),
                                        decoder_result.is_auipc.select(pc_addr, op1_val))
                            rs[i].vj[0] <= op1_val
                            op2_val = decoder_result.rs2_used.select(
                                rs2_val,
                                decoder_result.imm.bitcast(UInt(32))
                            )
                            rs[i].vk[0] <= op2_val
                            rs[i].qj[0] <= qj
                            rs[i].qk[0] <= qk
                            rs[i].qj_valid[0] <= qj_valid
                            rs[i].qk_valid[0] <= qk_valid
                            rs[i].rd[0] <= decoder_result.rd
                            rs[i].rob_idx[0] <= rob_idx.zext(Bits(ROB_IDX_WIDTH))
                            rs[i].imm[0] <= decoder_result.imm.bitcast(UInt(32))
                            rs[i].is_branch[0] <= decoder_result.is_branch
                            rs[i].is_B[0] <= decoder_result.is_B  # 条件分支 B 类型
                            rs[i].is_jal[0] <= decoder_result.is_jal
                            rs[i].is_jalr[0] <= decoder_result.is_jalr
                            rs[i].is_lui[0] <= decoder_result.is_lui
                            rs[i].is_auipc[0] <= decoder_result.is_auipc
                            rs[i].pc_addr[0] <= pc_addr
                            rs[i].is_syscall[0] <= decoder_result.is_ecall | decoder_result.is_ebreak

                with Condition(is_mul):
                    # 乘法指令 -> 发送到 MUL_RS（选择空闲的 RS entry）
                    MUL_RS_select = Bits(2)(MUL_RS_NUM)  # 默认无效值
                    for i in range(MUL_RS_NUM):
                        MUL_RS_select = (mul_rs[i].busy[0]).select(MUL_RS_select, Bits(2)(i))
                    log("issuer -> MUL_RS[{}]: rob_idx={} rd={} rs1_dep={} rs2_dep={}", 
                        MUL_RS_select, rob_idx, decoder_result.rd, qj, qk)
                    for i in range(MUL_RS_NUM):
                        with Condition(MUL_RS_select == Bits(2)(i)):
                            mul_rs[i].busy[0] <= Bits(1)(1)
                            mul_rs[i].op[0] <= decoder_result.alu_type
                            mul_rs[i].vj[0] <= rs1_val
                            mul_rs[i].vk[0] <= rs2_val
                            mul_rs[i].qj[0] <= qj
                            mul_rs[i].qk[0] <= qk
                            mul_rs[i].qj_valid[0] <= qj_valid
                            mul_rs[i].qk_valid[0] <= qk_valid
                            mul_rs[i].rd[0] <= decoder_result.rd
                            mul_rs[i].rob_idx[0] <= rob_idx.zext(Bits(ROB_IDX_WIDTH))

            stall_pc = pc_addr
        
        write_if_cond = (re == Bits(1)(1)) & (~stall) & decoder_result.rd_used & (decoder_result.rd != Bits(5)(0))
        write_if_reg_idx = decoder_result.rd
        write_if_value = rob_tag_plus1

        return IssueControl_signal.bundle(
            predict_valid = predict_valid,
            predict_target_pc = predict_target_pc,
            jalr_stall = jalr_stall,
            stall = stall,
            stall_pc = stall_pc,
        ), write_if_cond, write_if_reg_idx, write_if_value

class Fetcher(Module):
    def __init__(self):
        super().__init__(
            ports={}
        )
    @module.combinational
    def build(self):
        pc_reg = RegArray(UInt(32), 1, initializer=[0])
        pc_addr = pc_reg[0]
        return pc_reg, pc_addr


class FetchControl(Downstream):
    """
    统一的取指控制 Downstream
    整合来自 Issue 和 CDB 的所有控制信号，同周期传递给 Fetcher
    
    优先级（从高到低）：
    1. flush (mispredicted): 预测错误，跳转到 correct_pc（在 commit 时检测）
    2. jalr_resolved: JALR 执行完成，跳转到计算出的地址
    3. jalr_stall: 遇到 JALR，暂停取指
    4. predict_valid: B/JAL 预测跳转
    5. stall: 资源冲突 stall
    6. normal: PC + 4
    """
    def __init__(self):
        super().__init__()
    
    @downstream.combinational
    def build(self,
              issue_ctrl,      # IssueControl_signal RecordValue
              branch_ctrl,     # BranchControl_signal RecordValue（只用于 JALR）
              rob: ROB,        # 直接读取 ROB 检测 commit 时的 mispredicted
              ):
        # Issue 控制信号 - 使用 .value().optional() 模式
        issue_payload = issue_ctrl.value().optional(default=IssueControl_signal.bundle(
            predict_valid = Bits(1)(0),
            predict_target_pc = UInt(32)(0),
            jalr_stall = Bits(1)(0),
            stall = Bits(1)(0),
            stall_pc = UInt(32)(0),
        ).value())
        issue = IssueControl_signal.view(issue_payload)
        
        # Branch 控制信号（只用于 JALR resolved）
        branch_payload = branch_ctrl.value().optional(default=BranchControl_signal.bundle(
            jalr_resolved = Bits(1)(0),
            jalr_target_pc = UInt(32)(0),
            mispredicted = Bits(1)(0),
            correct_pc = UInt(32)(0),
        ).value())
        branch = BranchControl_signal.view(branch_payload)
        
        # ========== 在 Downstream 中直接检测 commit 时的 mispredicted ==========
        head = rob.head[0]
        can_commit = rob._read_busy(head) & rob._read_ready(head)
        is_branch_head = rob._read_is_branch(head)
        is_jalr_head = rob._read_is_jalr(head)
        is_jal_head = rob._read_is_jal(head)  # 需要排除 JAL
        predicted_taken = rob._read_predicted_taken(head)
        actual_taken = rob._read_actual_taken(head)
        actual_next_pc = rob._read_actual_next_pc(head)
        
        # B 类型条件分支：比较 predicted_taken 和 actual_taken
        # 只有 B 类型（非 JAL、非 JALR）才检查 misprediction
        is_B_branch = is_branch_head & (~is_jalr_head) & (~is_jal_head)
        b_mispredicted = is_B_branch & (predicted_taken != actual_taken)
        
        # commit 时检测到 mispredicted
        commit_mispredicted = can_commit & b_mispredicted
        commit_correct_pc = actual_next_pc
        
        log("FetchCtrl mispred check: can_commit={} is_B={} predicted={} actual={} mispred={}",
            can_commit, is_B_branch, predicted_taken, actual_taken, commit_mispredicted)
        
        # 计算最终的控制信号
        # 优先级：flush > jalr_resolved > jalr_stall > predict > stall > normal
        
        # 最终输出 - flush 来自 commit 阶段的检测
        do_flush = commit_mispredicted
        do_jalr_resume = branch.jalr_resolved & (~do_flush)
        do_jalr_stall = issue.jalr_stall & (~do_flush) & (~do_jalr_resume)
        do_predict = issue.predict_valid & (~do_flush) & (~do_jalr_resume) & (~do_jalr_stall)
        do_stall = issue.stall & (~do_flush) & (~do_jalr_resume) & (~do_jalr_stall) & (~do_predict)
        
        # 目标 PC - flush 时使用 correct_pc
        target_pc = do_flush.select(commit_correct_pc,
                    do_jalr_resume.select(branch.jalr_target_pc,
                    do_predict.select(issue.predict_target_pc,
                    issue.stall_pc)))  # stall 时保持当前 PC
        
        # 是否停止取指
        stop_fetch = do_jalr_stall
        
        # 是否重新启动取指（从停止状态恢复）
        restart_fetch = do_flush | do_jalr_resume
        
        # 是否跳转（不是 PC+4）
        do_jump = do_flush | do_jalr_resume | do_predict
        
        log("FetchCtrl: flush={} jalr_resume={} jalr_stall={} predict={} stall={} target=0x{:08x}",
            do_flush, do_jalr_resume, do_jalr_stall, do_predict, do_stall, target_pc)
        
        return do_flush, do_stall, do_jalr_stall, do_predict, do_jump, restart_fetch, target_pc, issue.stall_pc


class FetcherImpl(Downstream):
    """
    取指实现：计算取指地址和使能信号
    在统一内存架构中，输出取指请求给 MemoryArbiter
    
    注意：取指请求可能被数据访问抢占，此时需要重试
    使用寄存器跟踪上一周期是否被抢占，如果被抢占则重新取同一条指令
    """
    def __init__(self):
        super().__init__()
    @downstream.combinational
    def build(self,
            pc_reg: RegArray,
            pc_addr: Value,
            # FetchControl 的输出
            do_flush: Value,
            do_stall: Value,
            do_jalr_stall: Value,
            do_predict: Value,
            do_jump: Value,
            restart_fetch: Value,
            target_pc: Value,
            stall_pc: Value,
            # 数据访问信号（用于判断是否会被阻塞）
            data_write: Value,  # store 操作
            data_read: Value,   # load 操作
            issuer: Issuer):
        
        # 设置默认值
        do_flush = do_flush.optional(default=Bits(1)(0))
        do_stall = do_stall.optional(default=Bits(1)(0))
        do_jalr_stall = do_jalr_stall.optional(default=Bits(1)(0))
        do_predict = do_predict.optional(default=Bits(1)(0))
        do_jump = do_jump.optional(default=Bits(1)(0))
        restart_fetch = restart_fetch.optional(default=Bits(1)(0))
        target_pc = target_pc.optional(default=UInt(32)(0))
        stall_pc = stall_pc.optional(default=UInt(32)(0))
        pc_addr = pc_addr.optional(default=UInt(32)(0))
        data_write = data_write.optional(default=Bits(1)(0))
        data_read = data_read.optional(default=Bits(1)(0))
        
        # 计算是否有数据访问（会阻塞取指）
        has_data_access = data_write | data_read
        
        # 取指使能寄存器：跟踪是否处于停止状态
        re_reg = RegArray(Bits(1), 1, initializer=[1])
        # 保存被阻塞时的 PC
        blocked_pc_reg = RegArray(UInt(32), 1, initializer=[0])
        # 上一周期是否被阻塞
        was_blocked_reg = RegArray(Bits(1), 1, initializer=[0])
        was_fetch_blocked = was_blocked_reg[0]
        
        # 判断是否从停止状态恢复
        was_stopped = ~re_reg[0]
        resume_from_stop = was_stopped & restart_fetch
        
        # 计算最终的取指 PC
        # 如果上一周期被阻塞，需要重新取那条指令
        # 优先级：flush/jalr_resume > blocked_retry > predict > stall > normal
        fetch_pc = do_flush.select(target_pc,
                   restart_fetch.select(target_pc,
                   was_fetch_blocked.select(blocked_pc_reg[0],  # 被阻塞时重试上一个地址
                   do_predict.select(target_pc,
                   do_stall.select(stall_pc,
                   resume_from_stop.select(target_pc, pc_addr))))))
        
        # 计算取指使能
        # 停止条件：jalr_stall（且不是在恢复）
        # 恢复条件：restart_fetch
        re = do_stall.select(Bits(1)(1),  # stall 时继续取同一条
             restart_fetch.select(Bits(1)(1),  # 恢复时开始取指
             do_jalr_stall.select(Bits(1)(0),  # jalr_stall 时停止
             re_reg[0])))  # 否则保持之前状态
        
        re_reg[0] <= re
        
        # 保存当前取指 PC 以便被阻塞时重试
        blocked_pc_reg[0] <= fetch_pc
        
        # 当前周期是否会被阻塞
        will_be_blocked = re & has_data_access
        was_blocked_reg[0] <= will_be_blocked
        
        log("fetcherimpl: fetch_pc=0x{:08x} do_stall={} do_jump={} restart={} re={} was_blocked={} will_block={}", 
            fetch_pc, do_stall, do_jump, restart_fetch, re, was_fetch_blocked, will_be_blocked)
        
        # 只有在未被阻塞且取指使能时才更新 PC 和调用 issuer
        effective_fetch = re & (~was_fetch_blocked) & (~has_data_access)
        with Condition(effective_fetch == Bits(1)(1)):
            # 更新 PC 寄存器
            next_pc = do_jump.select(target_pc + UInt(32)(4), fetch_pc + UInt(32)(4))
            pc_reg[0] <= next_pc
            # 将当前 PC 传递给 issuer
            issuer.async_called(pc_addr=fetch_pc)
        
        # 被阻塞重试时，也需要发送取指请求（PC 不变）
        with Condition((re == Bits(1)(1)) & was_fetch_blocked & (~has_data_access)):
            # 重新发送取指请求，同时更新 PC
            next_pc = do_jump.select(target_pc + UInt(32)(4), fetch_pc + UInt(32)(4))
            pc_reg[0] <= next_pc
            issuer.async_called(pc_addr=fetch_pc)
        
        # 返回取指请求信号（给 MemoryArbiter 使用）
        return re, fetch_pc


class Driver(Module):
    def __init__(self):
        super().__init__(
            ports={}
        )
    @module.combinational
    def build(self, fetcher : Fetcher, committer : Commiter):
        is_init = RegArray(UInt(1), 1, initializer=[1])
        tick_reg = RegArray(UInt(8), 1, initializer=[0])
        with Condition(is_init[0] == UInt(1)(1)):
            is_init[0] <= UInt(1)(0)
            fetcher.async_called()
            committer.async_called()
            log("CPU Simulation Started")
        with Condition(is_init[0] == UInt(1)(0)):
            fetcher.async_called()
        committer.async_called()
        # heartbeat 翻转，驱动 CDB 下游每周期触发
        tick_reg[0] <= tick_reg[0] + UInt(8)(1)
        return tick_reg[0]


class FlushControl(Downstream):
    """
    Flush 控制 Downstream
    当检测到预测错误时，清理流水线状态
    
    注意：flush 发生时，Commiter 同周期会 commit 当前分支指令（head++）
    所以 tail 要设为 head+1，而不是 head
    """
    def __init__(self):
        super().__init__()
    
    @downstream.combinational
    def build(self,
              do_flush: Value,
              rat: RAT,
              rob: ROB,
              rs: list[RSEntry],
              mul_rs: list[MUL_RSEntry],  # 乘法保留站（2个）
              lsq: LSQEntry,
              ps: PartialStoreState,  # sb/sh 状态机
              metadata: Value):
        do_flush = do_flush.optional(default=Bits(1)(0))
        metadata = metadata.optional(default=UInt(8)(0))
        _ = metadata == metadata  # 确保每周期触发
        
        with Condition(do_flush):
            log("FLUSH: Misprediction detected! Clearing pipeline...")
            # 1. 清空 RAT
            rat.flush_all()
            
            # 2. 清空 ROB（但不调用 rob.flush()，因为要考虑 Commiter 同周期 commit）
            # Commiter 会把 head 设为 head+1，我们把 tail 也设为 head+1
            head = rob.head[0]
            next_head = ((head + UInt(ROB_IDX_WIDTH)(1)) & UInt(ROB_IDX_WIDTH)(FIFO_SIZE - 1)).bitcast(UInt(ROB_IDX_WIDTH))
            log("FLUSH: ROB tail {} -> {}", rob.tail[0], next_head)
            rob.tail[0] <= next_head
            # 清空所有 entry 的状态（Commiter 会清空 head 处的 entry）
            for i in range(FIFO_SIZE):
                # 跳过 head 处的 entry，让 Commiter 处理
                with Condition(UInt(ROB_IDX_WIDTH)(i) != head):
                    rob.busy[i][0] <= Bits(1)(0)
                    rob.ready[i][0] <= Bits(1)(0)
                    rob.is_branch[i][0] <= Bits(1)(0)
                    rob.is_syscall[i][0] <= Bits(1)(0)
                    rob.is_store[i][0] <= Bits(1)(0)
                    rob.is_jalr[i][0] <= Bits(1)(0)
                    rob.predicted_taken[i][0] <= Bits(1)(0)
                    rob.actual_taken[i][0] <= Bits(1)(0)
                    rob.actual_next_pc[i][0] <= UInt(32)(0)
            
            # 3. 清空所有 RS
            for i in range(RS_ENTRY_NUM):
                rs[i].busy[0] <= Bits(1)(0)
                rs[i].fired[0] <= Bits(1)(0)
                rs[i].qj_valid[0] <= Bits(1)(0)
                rs[i].qk_valid[0] <= Bits(1)(0)
            
            # 4. 清空所有 MUL_RS
            for i in range(MUL_RS_NUM):
                mul_rs[i].busy[0] <= Bits(1)(0)
                mul_rs[i].fired[0] <= Bits(1)(0)
                mul_rs[i].qj_valid[0] <= Bits(1)(0)
                mul_rs[i].qk_valid[0] <= Bits(1)(0)
            
            # 5. 清空 LSQ
            lsq.busy[0] <= Bits(1)(0)
            lsq.fired[0] <= Bits(1)(0)
            lsq.qj_valid[0] <= Bits(1)(0)
            lsq.qk_valid[0] <= Bits(1)(0)
            
            # 6. 清空 sb/sh 状态机
            ps.busy[0] <= Bits(1)(0)


current_path = os.path.dirname(os.path.abspath(__file__))
workspace = f'{current_path}/workspace/'

def build_CPU(depth_log=18):
    """
    构建 CPU (冯诺依曼架构，统一内存)
    
    使用单一 unified RAM 存储指令和数据，通过 MemoryArbiter 进行仲裁。
    内存文件: workspace/memory.hex (合并的指令+数据)
    """
    sys = SysBuilder("CPU")
    with sys:
        # 统一内存 (Von Neumann Architecture)
        # 存储指令和数据在同一个 RAM 中
        unified_mem = SRAM(width= 32,
                           depth= 1 << depth_log,
                           init_file= f"{workspace}/memory.hex")
        unified_mem.name = "unified_mem"
        
        regs = RegArray(UInt(32), 32, initializer=[0]*32)
        # 使用新的 RAT 类（32个独立RegArray）
        rat = RAT()
        # 使用 BHT 进行分支预测（64条目，2-bit饱和计数器）
        bht = BHT()

        fetcher = Fetcher()
        issuer = Issuer()
        issueimpl = IsserImpl()
        driver = Driver()
        rs = [RSEntry() for _ in range(RS_ENTRY_NUM)]
        rs_downstream = [RS_downstream() for _ in range(RS_ENTRY_NUM)]
        alu = [ALU() for _ in range(RS_ENTRY_NUM)]
        
        # 乘法器及其保留站（2个 RS entry，每个 RS 有独立乘法器）
        mul_rs = [MUL_RSEntry() for _ in range(MUL_RS_NUM)]
        mul_rs_downstream = [MUL_RS_downstream(rs_idx=i) for i in range(MUL_RS_NUM)]
        mul_regs = [MultiplierRegs() for _ in range(MUL_RS_NUM)]  # 每个 RS 独立乘法器
        multiplier_state = [MultiplierState() for _ in range(MUL_RS_NUM)]  # 每个乘法器的状态机
        
        rob = ROB()
        lsq = LSQEntry()
        lsq_downstream = LSQ_downstream()
        lsu = LSU()
        partial_store_state = PartialStoreState()  # sb/sh 状态机
        partial_store_downstream = PartialStore_downstream()  # sb/sh 第二周期处理
        mem_arbiter = MemoryArbiter()  # 统一内存仲裁器
        cdb_arbitrator = CDB_Arbitrator()
        committer = Commiter()
        fetcherimpl = FetcherImpl()
        fetch_control = FetchControl()
        flush_control = FlushControl()
        rat_downstream = RAT_downstream()

        # 构建各模块
        pc_reg, pc_addr = fetcher.build()
        # commiter 返回 store 操作和 RAT 清理信息
        mem_we, mem_addr, mem_data, clear_if_cond, clear_if_reg_idx, clear_if_expected_value = committer.build(
            rob = rob,
            regs = regs,
            rat = rat,  # 传入 RAT 对象
        )

        # LSU 现在使用统一内存
        lsu_cbd_signal = lsu.build(unified_mem=unified_mem)
        alu_cbd_signal_list = []
        for i in range(RS_ENTRY_NUM):
            alu_cbd_signal_list.append(alu[i].build())
        
        metadata = driver.build(
            fetcher=fetcher,
            committer=committer,
        )
        
        # 乘法器状态机（每个 RS 有独立乘法器）
        mul_broadcasts = []  # 收集所有乘法器的广播信号
        for i in range(MUL_RS_NUM):
            mul_rob_idx, mul_rd_data, mul_is_done = multiplier_state[i].build(
                mul_regs=mul_regs[i],
                rob=rob,
                metadata=metadata,
            )
            mul_broadcasts.append((mul_rob_idx, mul_rd_data, mul_is_done))
        
        # CDB Arbitrator - 无仲裁，返回所有广播信号
        cbd_signal, branch_ctrl, alu_broadcasts, lsu_broadcast = cdb_arbitrator.build(
            LSU_CBD_req=lsu_cbd_signal,
            ALU_CBD_req=alu_cbd_signal_list,
            rob=rob,
            bht=bht,  # 传入 BHT 用于更新
            metadata=metadata,
        )
        
        # PartialStore downstream - 处理 sb/sh 第二周期
        # 注意：必须在构建 all_broadcasts 之前调用，这样 ps_broadcast 可以包含在广播列表中
        ps_valid, ps_rob_idx, ps_store_data = partial_store_downstream.build(
            ps=partial_store_state,
            unified_mem=unified_mem,
            rob=rob,  # 直接写入 ROB
            metadata=metadata,
        )
        ps_broadcast = (ps_rob_idx, ps_store_data, ps_valid)
        
        # 构建所有广播信号列表：4 个 ALU + 1 个 LSU + 2 个乘法器 + 1 个 partial store = 8 条
        all_broadcasts = list(alu_broadcasts) + [lsu_broadcast] + mul_broadcasts + [ps_broadcast]
        
        # Issuer 使用统一内存
        issue_pc_addr, instr, re = issuer.build(unified_mem=unified_mem)
        
        # Issue 产生预测控制信号（使用 BHT 预测）
        # Issue 产生预测控制信号（使用 BHT 预测），直接读取 ROB 检测 flush
        issue_ctrl, rat_write_if_cond, rat_write_if_reg_idx, rat_write_if_value = issueimpl.build(
            pc_addr=issue_pc_addr,
            instr=instr,
            re=re,
            branch_ctrl=branch_ctrl,
            rob=rob,
            rs=rs,
            mul_rs=mul_rs,  # 添加乘法保留站
            lsq=lsq,
            rat=rat,
            regs=regs,
            bht=bht,  # 传入 BHT 用于预测
            cbd_signal=cbd_signal,
        )

        rat_downstream.build(
            rat = rat,
            write_if_cond = rat_write_if_cond,
            write_if_reg_idx = rat_write_if_reg_idx,
            write_if_value = rat_write_if_value,
            clear_if_cond = clear_if_cond,
            clear_if_reg_idx = clear_if_reg_idx,
            clear_if_expected_value = clear_if_expected_value,
        )
        
        # FetchControl 整合所有控制信号（直接读取 ROB 检测 mispredicted）
        do_flush, do_stall, do_jalr_stall, do_predict, do_jump, restart_fetch, target_pc, stall_pc = fetch_control.build(
            issue_ctrl=issue_ctrl,
            branch_ctrl=branch_ctrl,
            rob=rob,  # 传入 ROB 用于检测 commit 时的 mispredicted
        )
        
        # FlushControl 处理 flush 时的清理
        flush_control.build(
            do_flush=do_flush,
            rat=rat,
            rob=rob,
            rs=rs,
            mul_rs=mul_rs,  # 添加乘法保留站
            lsq=lsq,
            ps=partial_store_state,  # sb/sh 状态机
            metadata=metadata,
        )
        
        # LSQ downstream - 监听所有广播线（包括 partial store 广播）
        lsq_re, read_addr = lsq_downstream.build(
            lsq=lsq,
            all_broadcasts=all_broadcasts,  # 所有广播信号
            lsu=lsu,
            ps=partial_store_state,  # sb/sh 状态机
            rob=rob,
            regs=regs,
            issue_stall=do_stall,
            metadata=metadata,
        )
        
        # RS downstreams - 监听所有 8 条广播线
        for i in range(RS_ENTRY_NUM):
            rs_downstream[i].build(
                rs=rs[i],
                alu=alu[i],
                all_broadcasts=all_broadcasts,  # 所有广播信号
                issue_stall=do_stall,
                metadata=metadata,
            )
        
        # MUL_RS downstream - 每个 RS 有独立乘法器，监听所有广播线
        for i in range(MUL_RS_NUM):
            mul_rs_downstream[i].build(
                rs=mul_rs[i],
                mul_regs=mul_regs[i],  # 这个 RS 专属的乘法器
                all_broadcasts=all_broadcasts,  # 所有广播信号
                metadata=metadata,
            )

        # FetcherImpl 计算取指请求
        # 传递数据访问信号，让 FetcherImpl 内部判断是否会被阻塞
        fetch_re, fetch_addr = fetcherimpl.build(
            pc_reg=pc_reg,
            pc_addr=pc_addr,
            do_flush=do_flush,
            do_stall=do_stall,
            do_jalr_stall=do_jalr_stall,
            do_predict=do_predict,
            do_jump=do_jump,
            restart_fetch=restart_fetch,
            target_pc=target_pc,
            stall_pc=stall_pc,
            data_write=mem_we,    # store 操作
            data_read=lsq_re,     # load 操作
            issuer=issuer,
        )
        
        # 统一内存仲裁器：处理取指和数据访问的仲裁
        # 优先级：数据写入 > 数据读取 > 取指
        fetch_blocked = mem_arbiter.build(
            unified_mem=unified_mem,
            data_write=mem_we,
            data_write_addr=mem_addr,
            data_write_data=mem_data,
            data_read=lsq_re,
            data_read_addr=read_addr,
            fetch_re=fetch_re,
            fetch_addr=fetch_addr,
        )
        
    return sys

def main():
    import argparse

    # --sim-threshold 100 --idle-threshold 100 设置模拟器参数
    parser = argparse.ArgumentParser(description="Run CPU simulator")
    parser.add_argument("--sim-threshold", type=int, default=100, help="max simulation steps")
    parser.add_argument("--idle-threshold", type=int, default=100, help="idle cycles before stop")
    parser.add_argument("--no-verilator", action="store_true", help="skip running verilator")
    args = parser.parse_args()

    print(f"Config: sim_threshold={args.sim_threshold}, idle_threshold={args.idle_threshold}")

    sys = build_CPU(depth_log = 18)
    cfg = backend.config(
        resource_base='.',
        verilog=True,
        verbose=True,
        sim_threshold=args.sim_threshold,
        idle_threshold=args.idle_threshold,
    )
    sim,vcd = elaborate(sys=sys, **cfg)
    output = run_simulator(sim)
    print("simulate output is written in /workspace/log")
    with open(f"{workspace}/log", "w") as f:
        print(output, file = f)
    if not args.no_verilator:
        try:
            ver_output = run_verilator(vcd)
            print("verilator output is written in /workspace/verilator_log")
            with open(f"{workspace}/verilator_log", "w") as f:
                print(ver_output, file = f)
        except Exception as e:
            print("warning: running verilator failed:", e)

if __name__ == "__main__":
    main()
