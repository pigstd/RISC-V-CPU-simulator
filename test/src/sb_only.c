// 只测试 sb 指令，不依赖 lb
// 用 sw 初始化 word 为 0，然后用 sb 写入字节，最后用 lw 读取验证

volatile int word_data;

#ifdef __riscv
static inline void sb_inline(volatile char *ptr, int val) {
    __asm__ volatile ("sb %0, 0(%1)" : : "r"(val), "r"(ptr));
}
#else
static inline void sb_inline(volatile char *ptr, int val) {
    *ptr = (char)val;
}
#endif

int main() {
    // 初始化为 0
    word_data = 0;
    
    volatile char *base = (volatile char *)&word_data;
    
    // 用 sb 写入各个字节
    // 目标: 构建 0x44332211 (小端序: 11 22 33 44)
    sb_inline(base + 0, 0x11);  // 字节0 = 0x11
    sb_inline(base + 1, 0x22);  // 字节1 = 0x22
    sb_inline(base + 2, 0x33);  // 字节2 = 0x33
    sb_inline(base + 3, 0x44);  // 字节3 = 0x44
    
    // 用 lw 读取整个 word 验证
    int result = word_data;
    
    // 验证: result 应该是 0x44332211
    if (result == 0x44332211) {
        return 100;  // 正确
    } else {
        return 0;    // 错误
    }
}
