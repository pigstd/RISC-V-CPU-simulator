from assassyn.frontend import *
from .alu import ALU_CBD_signal
from .lsu import *
from .ROB import *
from .arbitrator import CBD_signal as CDBSignal

# 简化版 LSQ：单槽，依赖 CDB 信号来填充地址/数据


class LSQEntry:
    def __init__(self):
        self.busy = RegArray(Bits(1), 1, initializer=[0])
        self.is_load = RegArray(Bits(1), 1, initializer=[0])
        self.is_store = RegArray(Bits(1), 1, initializer=[0])
        self.rob_idx = RegArray(Bits(ROB_IDX_WIDTH), 1, initializer=[0])
        self.rd = RegArray(Bits(5), 1, initializer=[0])          # load 写回目标
        self.data = RegArray(UInt(32), 1, initializer=[0])       # store 数据
        # 依赖/就绪标志
        self.rd = RegArray(Bits(5), 1, initializer=[0])          # load 写回目标
        self.qj_valid = RegArray(Bits(1), 1, initializer=[0])
        self.qk_valid = RegArray(Bits(1), 1, initializer=[0])    # rs2 就绪标志
        self.qj = RegArray(Bits(REG_PENDING_WIDTH), 1, initializer=[0])          # rs1 对应的 ROB 条目
        self.qk = RegArray(Bits(REG_PENDING_WIDTH), 1, initializer=[0])          # rs2 对应的 ROB
        # 源值与立即数
        self.vj = RegArray(UInt(32), 1, initializer=[0])
        self.vk = RegArray(UInt(32), 1, initializer=[0])
        self.rs2_id = RegArray(Bits(5), 1, initializer=[0])      # rs2 编号，用于回退从寄存器读
        self.imm = RegArray(UInt(32), 1, initializer=[0])
        # 是否发射给 LSU
        self.fired = RegArray(Bits(1), 1, initializer=[0])
        # 内存访问宽度和符号扩展
        self.mem_width = RegArray(Bits(2), 1, initializer=[0])   # 00=byte, 01=half, 10=word
        self.is_load_signed = RegArray(Bits(1), 1, initializer=[0])  # 有符号加载


class LSQ_downstream(Downstream):
    """
    接收所有广播信号更新 LSQ entry，并在 commit/flush 后清空。
    sb/sh 需要两周期处理，第一周期发 load 请求，第二周期由 PartialStore_downstream 完成。
    """
    def __init__(self):
        super().__init__()

    @downstream.combinational
    def build(self,
              lsq: LSQEntry,
              all_broadcasts: list,  # 所有广播信号 [(rob_idx, rd_data, valid), ...]
              lsu : LSU,
              ps: PartialStoreState,  # sb/sh 状态机
              rob : ROB,
              regs: RegArray,
              issue_stall: Value,
              metadata: Value):
        issue_stall = issue_stall.optional(default=Bits(1)(0))
        metadata = metadata.optional(default=UInt(8)(0))
        _ = metadata == metadata
        log("LSQ downstream metadata={} busy={} qj_v={} qk_v={} rob_idx={}", metadata, lsq.busy[0], lsq.qj_valid[0], lsq.qk_valid[0], lsq.rob_idx[0])
        
        busy_flag = lsq.busy[0]
        
        # 监听所有广播信号，更新操作数
        for bcast_idx, (bcast_rob_idx, bcast_rd_data, bcast_valid) in enumerate(all_broadcasts):
            bcast_rob_idx = bcast_rob_idx.optional(default=UInt(ROB_IDX_WIDTH)(0))
            bcast_rd_data = bcast_rd_data.optional(default=UInt(32)(0))
            bcast_valid = bcast_valid.optional(default=Bits(1)(0))
            
            with Condition(bcast_valid & (busy_flag == Bits(1)(1))):
                # 如果有新的广播信号，更新 lsq 中等待的操作数
                with Condition((lsq.qj[0] == bcast_rob_idx) & ~lsq.qj_valid[0]):
                    lsq.vj[0] <= bcast_rd_data
                    lsq.qj_valid[0] <= Bits(1)(1)  # 标记为就绪
                    log("LSQ: update qj from bcast, rob={} data=0x{:08x}", bcast_rob_idx, bcast_rd_data)
                with Condition((lsq.qk[0] == bcast_rob_idx) & ~lsq.qk_valid[0]):
                    lsq.vk[0] <= bcast_rd_data
                    lsq.qk_valid[0] <= Bits(1)(1)  # 标记为就绪
                    log("LSQ: update qk from bcast, rob={} data=0x{:08x}", bcast_rob_idx, bcast_rd_data)
                    
                # 如果广播的 ROB 索引匹配当前 LSQ 的目标，清空 LSQ
                with Condition(bcast_rob_idx == lsq.rob_idx[0]):
                    lsq.busy[0] <= Bits(1)(0)
                    lsq.qj_valid[0] <= Bits(1)(0)
                    lsq.qk_valid[0] <= Bits(1)(0)
                    lsq.fired[0] <= Bits(1)(0)
        
        log("LSQ debug: busy={} is_load={} is_store={} qj_v={} qk_v={} has_no_store={}", lsq.busy[0], lsq.is_load[0], lsq.is_store[0], lsq.qj_valid[0], lsq.qk_valid[0], rob.has_no_store())
        with Condition(lsq.busy[0] & ~(lsq.qj_valid[0] & lsq.qk_valid[0])):
            log("LSQ waiting rob_idx={} qj_valid={} qk_valid={} qj={} qk={}", lsq.rob_idx[0], lsq.qj_valid[0], lsq.qk_valid[0], lsq.qj[0], lsq.qk[0])
            # 如果依赖的生产者已提交（rob.busy=0），直接从寄存器补全
            with Condition(~lsq.qk_valid[0] & (rob._read_busy(lsq.qk[0]) == Bits(1)(0))):
                lsq.vk[0] <= regs[lsq.rs2_id[0]]
                lsq.qk_valid[0] <= Bits(1)(1)
        
        # 计算 store 是否是 partial store (sb/sh)
        is_partial_store = lsq.is_store[0] & (lsq.mem_width[0] != Bits(2)(2))
        is_full_word_store = lsq.is_store[0] & (lsq.mem_width[0] == Bits(2)(2))
        
        # 计算地址
        store_addr = lsq.vj[0] + lsq.imm[0]
        
        # re 信号：load 或 sb/sh 第一周期的 load 请求
        # 注意：sb/sh 第一周期需要发 load 请求，第二周期也需要保持 re（因为 PartialStore_downstream 需要读 dout）
        re_for_load = lsq.busy[0] & (lsq.qj_valid[0] & lsq.qk_valid[0]) & (~lsq.fired[0]) & lsq.is_load[0] & rob.has_no_store()
        re_for_partial_store_phase1 = lsq.busy[0] & (lsq.qj_valid[0] & lsq.qk_valid[0]) & (~lsq.fired[0]) & is_partial_store & (~ps.busy[0])
        re_for_partial_store_phase2 = ps.busy[0]  # 第二周期继续读
        re = re_for_load | re_for_partial_store_phase1 | re_for_partial_store_phase2
        
        with Condition(lsq.busy[0] & (lsq.qj_valid[0] & lsq.qk_valid[0]) & (~lsq.fired[0])):
            # ===== 普通 sw (full word store) =====
            with Condition(is_full_word_store):
                log("LSQ fire store (sw): rob_idx={} addr=0x{:08x} data=0x{:08x}", lsq.rob_idx[0], store_addr, lsq.vk[0])
                lsu.async_called(
                    lsu_signal=LSU_signal.bundle(
                        is_load=Bits(1)(0),
                        is_store=Bits(1)(1),
                        ROB_idx=lsq.rob_idx[0],
                        address=store_addr,
                        rs2_value=lsq.vk[0],
                        mem_width=lsq.mem_width[0],
                        is_load_signed=Bits(1)(0),
                    )
                )
                lsq.fired[0] <= Bits(1)(1)
            
            # ===== sb/sh (partial store) 第一周期 =====
            with Condition(is_partial_store & (~ps.busy[0])):
                log("LSQ fire sb/sh phase 1: rob_idx={} addr=0x{:08x} data=0x{:08x} mem_width={}", 
                    lsq.rob_idx[0], store_addr, lsq.vk[0], lsq.mem_width[0])
                # 设置状态机
                ps.busy[0] <= Bits(1)(1)
                ps.rob_idx[0] <= lsq.rob_idx[0].bitcast(UInt(ROB_IDX_WIDTH))
                ps.address[0] <= store_addr
                ps.rs2_value[0] <= lsq.vk[0]
                ps.mem_width[0] <= lsq.mem_width[0]
                # 标记 LSQ 已发射（但不调用 LSU，因为这只是发 load 请求）
                lsq.fired[0] <= Bits(1)(1)
                # 注意：不需要调用 lsu.async_called，因为我们只是发 load 请求
                # MemoryArbiter 会根据 re 信号发送 load 请求
            
            # ===== 普通 load =====
            with Condition(lsq.is_load[0] & rob.has_no_store()):
                log("LSQ fire load: rob_idx={} addr=0x{:08x} mem_width={} is_load_signed={}", 
                    lsq.rob_idx[0], store_addr, lsq.mem_width[0], lsq.is_load_signed[0])
                lsu.async_called(
                    lsu_signal=LSU_signal.bundle(
                        is_load=Bits(1)(1),
                        is_store=Bits(1)(0),
                        ROB_idx=lsq.rob_idx[0],
                        address=store_addr,
                        rs2_value=Bits(32)(0),
                        mem_width=lsq.mem_width[0],
                        is_load_signed=lsq.is_load_signed[0],
                    )
                )
                lsq.fired[0] <= Bits(1)(1)
        
        # re 地址：load 使用 lsq 地址，partial store 第二周期使用 ps 地址
        re_addr = ps.busy[0].select(ps.address[0], store_addr)
        
        return re, re_addr
