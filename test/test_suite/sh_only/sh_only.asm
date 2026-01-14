
/home/louhao/System-2025/RISC-V-CPU-simulator/test/test_suite/sh_only/sh_only.elf:     file format elf32-littleriscv


Disassembly of section .text:

00000000 <_start>:
   0:	00020137          	lui	sp,0x20
   4:	03c000ef          	jal	ra,40 <main>
   8:	00100073          	ebreak

0000000c <__main_loop>:
   c:	0000006f          	j	c <__main_loop>

00000010 <sh_inline>:
  10:	fe010113          	addi	sp,sp,-32 # 1ffe0 <word_data+0x1dfe0>
  14:	00812e23          	sw	s0,28(sp)
  18:	02010413          	addi	s0,sp,32
  1c:	fea42623          	sw	a0,-20(s0)
  20:	feb42423          	sw	a1,-24(s0)
  24:	fe842783          	lw	a5,-24(s0)
  28:	fec42703          	lw	a4,-20(s0)
  2c:	00f71023          	sh	a5,0(a4)
  30:	00000013          	nop
  34:	01c12403          	lw	s0,28(sp)
  38:	02010113          	addi	sp,sp,32
  3c:	00008067          	ret

00000040 <main>:
  40:	fe010113          	addi	sp,sp,-32
  44:	00112e23          	sw	ra,28(sp)
  48:	00812c23          	sw	s0,24(sp)
  4c:	02010413          	addi	s0,sp,32
  50:	000027b7          	lui	a5,0x2
  54:	0007a023          	sw	zero,0(a5) # 2000 <word_data>
  58:	000027b7          	lui	a5,0x2
  5c:	00078793          	mv	a5,a5
  60:	fef42623          	sw	a5,-20(s0)
  64:	000027b7          	lui	a5,0x2
  68:	21178593          	addi	a1,a5,529 # 2211 <word_data+0x211>
  6c:	fec42503          	lw	a0,-20(s0)
  70:	fa1ff0ef          	jal	ra,10 <sh_inline>
  74:	fec42783          	lw	a5,-20(s0)
  78:	00278713          	addi	a4,a5,2
  7c:	000047b7          	lui	a5,0x4
  80:	43378593          	addi	a1,a5,1075 # 4433 <word_data+0x2433>
  84:	00070513          	mv	a0,a4
  88:	f89ff0ef          	jal	ra,10 <sh_inline>
  8c:	000027b7          	lui	a5,0x2
  90:	0007a783          	lw	a5,0(a5) # 2000 <word_data>
  94:	fef42423          	sw	a5,-24(s0)
  98:	fe842703          	lw	a4,-24(s0)
  9c:	443327b7          	lui	a5,0x44332
  a0:	21178793          	addi	a5,a5,529 # 44332211 <word_data+0x44330211>
  a4:	00f71663          	bne	a4,a5,b0 <main+0x70>
  a8:	06400793          	li	a5,100
  ac:	0080006f          	j	b4 <main+0x74>
  b0:	00000793          	li	a5,0
  b4:	00078513          	mv	a0,a5
  b8:	01c12083          	lw	ra,28(sp)
  bc:	01812403          	lw	s0,24(sp)
  c0:	02010113          	addi	sp,sp,32
  c4:	00008067          	ret
