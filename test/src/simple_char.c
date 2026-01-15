// 简单 char 测试 - 测试 lb/lbu 指令

volatile signed char gbuf[4];
volatile unsigned char ubuf[4];

#ifdef __riscv
// RISC-V: 使用内联汇编强制生成 lb/lbu 指令
static inline int lb_inline(volatile signed char *ptr) {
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
// x86: 普通 C 代码生成预期答案
static inline int lb_inline(volatile signed char *ptr) {
    return *ptr;  // signed char 自动符号扩展
}

static inline int lbu_inline(volatile unsigned char *ptr) {
    return *ptr;  // unsigned char 零扩展
}
#endif

int main() {
    // 存储测试数据 (sb)
    gbuf[0] = -1;     // 0xFF -> lb 返回 -1
    gbuf[1] = 50;     // 0x32 -> lb 返回 50
    ubuf[0] = 200;    // 0xC8 -> lbu 返回 200
    ubuf[1] = 50;     // 0x32 -> lbu 返回 50
    
    // 测试 lb (符号扩展) 和 lbu (零扩展)
    int s0 = lb_inline(&gbuf[0]);   // lb: -1 (符号扩展)
    int s1 = lb_inline(&gbuf[1]);   // lb: 50
    int u0 = lbu_inline(&ubuf[0]);  // lbu: 200 (零扩展)
    int u1 = lbu_inline(&ubuf[1]);  // lbu: 50
    
    // 验证结果
    int result = 0;
    if (s0 == -1) result += 10;     // lb 符号扩展正确
    if (s1 == 50) result += 20;     // lb 正数正确
    if (u0 == 200) result += 30;    // lbu 正确
    if (u1 == 50) result += 40;     // lbu 正确
    
    return result;  // 预期: 100
}
