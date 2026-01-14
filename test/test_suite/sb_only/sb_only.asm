
/home/louhao/System-2025/RISC-V-CPU-simulator/test/test_suite/sb_only/sb_only.elf:     file format elf32-littleriscv


Disassembly of section .text:

00000000 <_start>:
   0:	00020137          	lui	sp,0x20
   4:	03c000ef          	jal	ra,40 <main>
   8:	00100073          	ebreak

0000000c <__main_loop>:
   c:	0000006f          	j	c <__main_loop>

00000010 <sb_inline>:
  10:	fe010113          	addi	sp,sp,-32 # 1ffe0 <word_data+0x1dfe0>
  14:	00812e23          	sw	s0,28(sp)
  18:	02010413          	addi	s0,sp,32
  1c:	fea42623          	sw	a0,-20(s0)
  20:	feb42423          	sw	a1,-24(s0)
  24:	fe842783          	lw	a5,-24(s0)
  28:	fec42703          	lw	a4,-20(s0)
  2c:	00f70023          	sb	a5,0(a4)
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
  64:	01100593          	li	a1,17
  68:	fec42503          	lw	a0,-20(s0)
  6c:	fa5ff0ef          	jal	ra,10 <sb_inline>
  70:	fec42783          	lw	a5,-20(s0)
  74:	00178793          	addi	a5,a5,1 # 2001 <word_data+0x1>
  78:	02200593          	li	a1,34
  7c:	00078513          	mv	a0,a5
  80:	f91ff0ef          	jal	ra,10 <sb_inline>
  84:	fec42783          	lw	a5,-20(s0)
  88:	00278793          	addi	a5,a5,2
  8c:	03300593          	li	a1,51
  90:	00078513          	mv	a0,a5
  94:	f7dff0ef          	jal	ra,10 <sb_inline>
  98:	fec42783          	lw	a5,-20(s0)
  9c:	00378793          	addi	a5,a5,3
  a0:	04400593          	li	a1,68
  a4:	00078513          	mv	a0,a5
  a8:	f69ff0ef          	jal	ra,10 <sb_inline>
  ac:	000027b7          	lui	a5,0x2
  b0:	0007a783          	lw	a5,0(a5) # 2000 <word_data>
  b4:	fef42423          	sw	a5,-24(s0)
  b8:	fe842703          	lw	a4,-24(s0)
  bc:	443327b7          	lui	a5,0x44332
  c0:	21178793          	addi	a5,a5,529 # 44332211 <word_data+0x44330211>
  c4:	00f71663          	bne	a4,a5,d0 <main+0x90>
  c8:	06400793          	li	a5,100
  cc:	0080006f          	j	d4 <main+0x94>
  d0:	00000793          	li	a5,0
  d4:	00078513          	mv	a0,a5
  d8:	01c12083          	lw	ra,28(sp)
  dc:	01812403          	lw	s0,24(sp)
  e0:	02010113          	addi	sp,sp,32
  e4:	00008067          	ret
