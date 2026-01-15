// 只测试 lb 指令，不依赖 sb
// 用 sw 存储一个 word，然后用 lb 从不同字节位置读取

volatile int word_data;

#ifdef __riscv
static inline int lb_inline(volatile char *ptr) {
    int result;
    __asm__ volatile ("lb %0, 0(%1)" : "=r"(result) : "r"(ptr));
    return result;
}

static inline int lbu_inline(volatile unsigned char *ptr) {
    int result;
    __asm__ volatile ("lbu %0, 0(%1)" : "=r"(result) : "r"(ptr));
    return result;
}
#else
static inline int lb_inline(volatile char *ptr) {
    return *ptr;
}

static inline int lbu_inline(volatile unsigned char *ptr) {
    return *ptr;
}
#endif

int main() {
    // 用 sw 存储一个 word: 0x807F3211 (小端序: 11 32 7F 80)
    // 字节0: 0x11 = 17
    // 字节1: 0x32 = 50  
    // 字节2: 0x7F = 127 (正数最大)
    // 字节3: 0x80 = 128 (lb: -128, lbu: 128)
    word_data = 0x807F3211;
    
    volatile char *base = (volatile char *)&word_data;
    
    // lb 测试 (符号扩展)
    int b0 = lb_inline(base + 0);   // 0x11 = 17
    int b1 = lb_inline(base + 1);   // 0x32 = 50
    int b2 = lb_inline(base + 2);   // 0x7F = 127
    int b3 = lb_inline(base + 3);   // 0x80 = -128 (符号扩展)
    
    // lbu 测试 (零扩展)
    int u3 = lbu_inline((volatile unsigned char *)(base + 3)); // 0x80 = 128
    
    int result = 0;
    if (b0 == 17) result += 1;
    if (b1 == 50) result += 2;
    if (b2 == 127) result += 4;
    if (b3 == -128) result += 8;   // lb 符号扩展
    if (u3 == 128) result += 16;   // lbu 零扩展
    
    return result;  // 预期: 1+2+4+8+16 = 31
}
