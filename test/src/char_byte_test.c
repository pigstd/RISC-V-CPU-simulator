// 综合测试 char/byte 读写 - 测试 lb/sb 指令

volatile signed char sbuf[4];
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
    return *ptr;
}

static inline int lbu_inline(volatile unsigned char *ptr) {
    return *ptr;
}
#endif

int main() {
    // 测试 sb (store byte)
    sbuf[0] = 10;
    sbuf[1] = -20;   // 负数，测试符号
    sbuf[2] = 30;
    ubuf[0] = 100;
    ubuf[1] = 200;   // 大于127
    ubuf[2] = 50;
    
    // 测试 lb (load byte with sign extension)
    int s0 = lb_inline(&sbuf[0]);   // 10
    int s1 = lb_inline(&sbuf[1]);   // -20
    int s2 = lb_inline(&sbuf[2]);   // 30
    
    // 测试 lbu (load byte unsigned)
    int u0 = lbu_inline(&ubuf[0]);  // 100
    int u1 = lbu_inline(&ubuf[1]);  // 200
    int u2 = lbu_inline(&ubuf[2]);  // 50
    
    // 验证结果
    int result = 0;
    if (s0 == 10) result += 10;
    if (s1 == -20) result += 20;    // lb 符号扩展关键测试
    if (s2 == 30) result += 30;
    if (u0 == 100) result += 15;
    if (u1 == 200) result += 25;    // lbu 零扩展关键测试
    if (u2 == 50) result += 50;
    
    return result;  // 预期: 150
}
