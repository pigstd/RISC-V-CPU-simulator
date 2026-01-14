from assassyn.frontend import *
try:
    from .instruction import *
    from .ROB import ROB_IDX_WIDTH
except ImportError:
    from Tomasulo.src.instruction import *
    from Tomasulo.src.ROB import ROB_IDX_WIDTH

LSU_signal = Record(
    is_load = Bits(1),
    is_store = Bits(1),
    ROB_idx = UInt(ROB_IDX_WIDTH),    # 指令在 ROB 中的索引
    address = UInt(32),   # 计算得到的内存地址
    rs2_value = UInt(32), # 源操作数 2 的值（仅用于存储指令）
    mem_width = Bits(2),  # 内存访问宽度：00=byte, 01=half, 10=word
    is_load_signed = Bits(1),  # 有符号加载
)

LSU_CBD_signal = Record(
    ROB_idx = UInt(ROB_IDX_WIDTH),    # 指令在 ROB 中的索引
    rd_data = UInt(32),   # 写回数据 (仅用于 load 指令)
    valid = Bits(1),     # 数据有效标志
    is_load = Bits(1),  # 是否为 load 指令
    is_store = Bits(1), # 是否为 store 指令
    store_addr = UInt(32), # store 地址
    store_data = UInt(32), # store 数据
)


# sb/sh 部分存储的状态寄存器（全局）
class PartialStoreState:
    """
    sb/sh 部分存储的状态寄存器
    sb/sh 需要两个周期：
    - 周期1: 发送 load 请求读取整个 word，设置 busy=1
    - 周期2: 从 dout 读取 word，修改字节/半字，返回完整的 store 数据
    """
    def __init__(self):
        self.busy = RegArray(Bits(1), 1, initializer=[0])  # 状态机是否繁忙
        self.rob_idx = RegArray(UInt(ROB_IDX_WIDTH), 1, initializer=[0])
        self.address = RegArray(UInt(32), 1, initializer=[0])  # 存储地址
        self.rs2_value = RegArray(UInt(32), 1, initializer=[0])  # 要存储的数据（低字节/半字）
        self.mem_width = RegArray(Bits(2), 1, initializer=[0])  # 00=byte, 01=half


# LSU 处理 load/store 请求
# 在统一内存架构中，LSU 不直接访问 SRAM，而是输出访问请求给 MemoryArbiter
class LSU(Module):
    def __init__(self):
        super().__init__(ports = {
            "lsu_signal" : Port(LSU_signal),
        })
        
    @module.combinational
    def build(self, unified_mem: SRAM):
        """
        LSU build: 处理 load/store 请求
        unified_mem: 统一内存，LSU 从中读取 load 数据
        
        注意：sb/sh 的两周期处理由 PartialStore_downstream 处理
        LSU 只处理普通 load 和 sw
        """
        LSU_signal = self.pop_all_ports(True)
        
        log("LSU: req is_load={} is_store={} addr=0x{:08x} rs2=0x{:08x} rob_idx={} mem_width={} is_load_signed={}", 
            LSU_signal.is_load, LSU_signal.is_store, LSU_signal.address, LSU_signal.rs2_value, 
            LSU_signal.ROB_idx, LSU_signal.mem_width, LSU_signal.is_load_signed)
        
        # 从统一内存读取数据（load 操作）
        full_word = unified_mem.dout[0].bitcast(UInt(32))
        
        # 根据地址低 2 位选择字节/半字
        # 注意：Assassyn slice [l:r] 包含 r，所以 [0:1] 是 2 位
        byte_offset = LSU_signal.address[0:1].bitcast(Bits(2))
        byte0 = full_word[0:7].bitcast(Bits(8))
        byte1 = full_word[8:15].bitcast(Bits(8))
        byte2 = full_word[16:23].bitcast(Bits(8))
        byte3 = full_word[24:31].bitcast(Bits(8))
        
        selected_byte = (byte_offset == Bits(2)(0)).select(byte0,
                        (byte_offset == Bits(2)(1)).select(byte1,
                        (byte_offset == Bits(2)(2)).select(byte2, byte3)))
        
        byte_sign_bit = selected_byte[7:7].bitcast(Bits(1))
        byte_sext = concat(LSU_signal.is_load_signed.select(
                        byte_sign_bit.select(Bits(24)(0xFFFFFF), Bits(24)(0)),
                        Bits(24)(0)),
                    selected_byte).bitcast(UInt(32))
        
        half_offset = LSU_signal.address[1:1].bitcast(Bits(1))
        low_half = full_word[0:15].bitcast(Bits(16))
        high_half = full_word[16:31].bitcast(Bits(16))
        selected_half = half_offset.select(high_half, low_half)
        
        half_sign_bit = selected_half[15:15].bitcast(Bits(1))
        half_sext = concat(LSU_signal.is_load_signed.select(
                        half_sign_bit.select(Bits(16)(0xFFFF), Bits(16)(0)),
                        Bits(16)(0)),
                    selected_half).bitcast(UInt(32))
        
        # load 结果
        rd_data = (LSU_signal.mem_width == Bits(2)(0)).select(byte_sext,
                  (LSU_signal.mem_width == Bits(2)(1)).select(half_sext, full_word))
        
        log("LSU: full_word=0x{:08x} byte_offset={} selected_byte=0x{:02x} rd_data=0x{:08x}",
            full_word, byte_offset, selected_byte, rd_data)
        
        return LSU_CBD_signal.bundle(
            ROB_idx = LSU_signal.ROB_idx,
            rd_data = LSU_signal.is_load.select(rd_data, UInt(32)(0)),
            valid = Bits(1)(1),
            is_load = LSU_signal.is_load,
            is_store = LSU_signal.is_store,
            store_addr = LSU_signal.address,
            store_data = LSU_signal.rs2_value,
        )


class PartialStore_downstream(Downstream):
    """
    处理 sb/sh 的两周期操作
    
    sb/sh 流程：
    - 周期1: LSQ_downstream 发射 sb/sh，设置 ps.busy=1，发送 load 请求
    - 周期2: 本 downstream 检测 ps.busy=1，从 dout 读取 word，修改字节/半字，
             写入 ROB 并广播完成信号
    """
    def __init__(self):
        super().__init__()
    
    @downstream.combinational
    def build(self,
              ps: PartialStoreState,
              unified_mem: SRAM,
              rob,  # ROB 类型，直接写入
              metadata: Value):
        metadata = metadata.optional(default=UInt(8)(0))
        _ = metadata == metadata  # 确保每周期触发
        
        # 从 dout 读取 word（无论状态如何都读取，避免 optional 问题）
        full_word = unified_mem.dout[0].bitcast(UInt(32))
        
        # 提取各个字节
        # 注意：Assassyn slice [l:r] 包含 r，所以 [0:7] 是 8 位
        byte0 = full_word[0:7].bitcast(Bits(8))
        byte1 = full_word[8:15].bitcast(Bits(8))
        byte2 = full_word[16:23].bitcast(Bits(8))
        byte3 = full_word[24:31].bitcast(Bits(8))
        
        # 提取各个半字
        low_half = full_word[0:15].bitcast(Bits(16))
        high_half = full_word[16:31].bitcast(Bits(16))
        
        # 从状态机获取信息
        ps_byte_offset = ps.address[0][0:1].bitcast(Bits(2))
        ps_half_offset = ps.address[0][1:1].bitcast(Bits(1))
        ps_new_byte = ps.rs2_value[0][0:7].bitcast(Bits(8))
        ps_new_half = ps.rs2_value[0][0:15].bitcast(Bits(16))
        
        # 修改字节
        sb_byte0 = (ps_byte_offset == Bits(2)(0)).select(ps_new_byte, byte0)
        sb_byte1 = (ps_byte_offset == Bits(2)(1)).select(ps_new_byte, byte1)
        sb_byte2 = (ps_byte_offset == Bits(2)(2)).select(ps_new_byte, byte2)
        sb_byte3 = (ps_byte_offset == Bits(2)(3)).select(ps_new_byte, byte3)
        sb_word = concat(sb_byte3, concat(sb_byte2, concat(sb_byte1, sb_byte0))).bitcast(UInt(32))
        
        # 修改半字
        sh_low = ps_half_offset.select(low_half, ps_new_half)
        sh_high = ps_half_offset.select(ps_new_half, high_half)
        sh_word = concat(sh_high, sh_low).bitcast(UInt(32))
        
        # 根据 mem_width 选择
        modified_word = (ps.mem_width[0] == Bits(2)(0)).select(sb_word, sh_word)
        
        # 对齐到 word 地址
        word_aligned_addr = (ps.address[0] >> UInt(32)(2)) << UInt(32)(2)
        
        # 输出（使用条件选择而不是 with Condition 内赋值）
        valid = ps.busy[0]  # 当状态机繁忙时有效
        rob_idx = ps.rob_idx[0]
        store_addr = word_aligned_addr
        store_data = modified_word
        
        # 检查状态机是否繁忙（第二周期）
        with Condition(ps.busy[0]):
            log("PartialStore: phase 2 - completing sb/sh")
            log("PartialStore: full_word=0x{:08x} byte_offset={} new_byte=0x{:02x} modified=0x{:08x} addr=0x{:08x}",
                full_word, ps_byte_offset, ps_new_byte, modified_word, word_aligned_addr)
            
            # 直接写入 ROB
            rob._write_ready(ps.rob_idx[0], Bits(1)(1))
            rob.store_addr[ps.rob_idx[0]] <= word_aligned_addr.bitcast(UInt(32))
            rob.store_data[ps.rob_idx[0]] <= modified_word.bitcast(UInt(32))
            log("PartialStore: write ROB rob_idx={} store_addr=0x{:08x} store_data=0x{:08x}",
                ps.rob_idx[0], word_aligned_addr, modified_word)
            
            # 清除状态机
            ps.busy[0] <= Bits(1)(0)
        
        # 返回广播信号，让 LSQ 知道这个 store 完成了
        return valid, rob_idx, store_data
