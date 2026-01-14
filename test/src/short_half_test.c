// 综合测试 short/halfword 读写 - 测试 lh/sh 指令

volatile signed short sbuf[4];
volatile unsigned short ubuf[4];

#ifdef __riscv
// RISC-V: 使用内联汇编强制生成 lh/lhu 指令
static inline int lh_inline(volatile signed short *ptr) {
    int result;
    __asm__ volatile ("lh %0, 0(%1)" : "=r"(result) : "r"(ptr));
    return result;
}

static inline int lhu_inline(volatile unsigned short *ptr) {
    int result;
    __asm__ volatile ("lhu %0, 0(%1)" : "=r"(result) : "r"(ptr));
    return result;
}
#else
// x86: 普通 C 代码生成预期答案
static inline int lh_inline(volatile signed short *ptr) {
    return *ptr;
}

static inline int lhu_inline(volatile unsigned short *ptr) {
    return *ptr;
}
#endif

int main() {
    // 测试 sh (store halfword)
    sbuf[0] = 100;
    sbuf[1] = -200;   // 负数，测试符号
    sbuf[2] = 300;
    ubuf[0] = 1000;
    ubuf[1] = 40000;  // 大于32767
    ubuf[2] = 500;
    
    // 测试 lh (load halfword with sign extension)
    int s0 = lh_inline(&sbuf[0]);   // 100
    int s1 = lh_inline(&sbuf[1]);   // -200
    int s2 = lh_inline(&sbuf[2]);   // 300
    
    // 测试 lhu (load halfword unsigned)
    int u0 = lhu_inline(&ubuf[0]);  // 1000
    int u1 = lhu_inline(&ubuf[1]);  // 40000
    int u2 = lhu_inline(&ubuf[2]);  // 500
    
    // 验证结果
    int result = 0;
    if (s0 == 100) result += 10;
    if (s1 == -200) result += 20;    // lh 符号扩展关键测试
    if (s2 == 300) result += 30;
    if (u0 == 1000) result += 15;
    if (u1 == 40000) result += 25;   // lhu 零扩展关键测试
    if (u2 == 500) result += 50;
    
    return result;  // 预期: 150
}
