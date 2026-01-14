// 简单 short 测试 - 测试 lh/lhu 指令

volatile signed short gbuf[4];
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
    return *ptr;  // signed short 自动符号扩展
}

static inline int lhu_inline(volatile unsigned short *ptr) {
    return *ptr;  // unsigned short 零扩展
}
#endif

int main() {
    // 存储测试数据 (sh)
    gbuf[0] = -1;      // 0xFFFF -> lh 返回 -1
    gbuf[1] = 100;     // 0x0064 -> lh 返回 100
    ubuf[0] = 60000;   // 0xEA60 -> lhu 返回 60000
    ubuf[1] = 100;     // 0x0064 -> lhu 返回 100
    
    // 测试 lh (符号扩展) 和 lhu (零扩展)
    int s0 = lh_inline(&gbuf[0]);   // lh: -1 (符号扩展)
    int s1 = lh_inline(&gbuf[1]);   // lh: 100
    int u0 = lhu_inline(&ubuf[0]);  // lhu: 60000 (零扩展)
    int u1 = lhu_inline(&ubuf[1]);  // lhu: 100
    
    // 验证结果
    int result = 0;
    if (s0 == -1) result += 10;      // lh 符号扩展正确
    if (s1 == 100) result += 20;     // lh 正数正确
    if (u0 == 60000) result += 30;   // lhu 正确
    if (u1 == 100) result += 40;     // lhu 正确
    
    return result;  // 预期: 100
}
