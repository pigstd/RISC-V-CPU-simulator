// 只测试 sh 指令，不依赖 lh
// 用 sw 初始化 word 为 0，然后用 sh 写入半字，最后用 lw 读取验证

volatile int word_data;

#ifdef __riscv
static inline void sh_inline(volatile short *ptr, int val) {
    __asm__ volatile ("sh %0, 0(%1)" : : "r"(val), "r"(ptr));
}
#else
static inline void sh_inline(volatile short *ptr, int val) {
    *ptr = (short)val;
}
#endif

int main() {
    // 初始化为 0
    word_data = 0;
    
    volatile short *base = (volatile short *)&word_data;
    
    // 用 sh 写入各个半字
    // 目标: 构建 0x44332211 (小端序: 2211 4433)
    sh_inline(base + 0, 0x2211);  // 低半字 = 0x2211
    sh_inline(base + 1, 0x4433);  // 高半字 = 0x4433
    
    // 用 lw 读取整个 word 验证
    int result = word_data;
    
    // 验证: result 应该是 0x44332211
    if (result == 0x44332211) {
        return 100;  // 正确
    } else {
        return 0;    // 错误
    }
}
