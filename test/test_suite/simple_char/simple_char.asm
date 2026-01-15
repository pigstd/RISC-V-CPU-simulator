
/home/louhao/System-2025/RISC-V-CPU-simulator/test/test_suite/simple_char/simple_char.elf:     file format elf32-littleriscv


Disassembly of section .text:

00000000 <_start>:
   0:	00020137          	lui	sp,0x20
   4:	06c000ef          	jal	ra,70 <main>
   8:	00100073          	ebreak

0000000c <__main_loop>:
   c:	0000006f          	j	c <__main_loop>

00000010 <lb_inline>:
  10:	fd010113          	addi	sp,sp,-48 # 1ffd0 <ubuf+0x1dfcc>
  14:	02812623          	sw	s0,44(sp)
  18:	03010413          	addi	s0,sp,48
  1c:	fca42e23          	sw	a0,-36(s0)
  20:	fdc42783          	lw	a5,-36(s0)
  24:	00078783          	lb	a5,0(a5)
  28:	fef42623          	sw	a5,-20(s0)
  2c:	fec42783          	lw	a5,-20(s0)
  30:	00078513          	mv	a0,a5
  34:	02c12403          	lw	s0,44(sp)
  38:	03010113          	addi	sp,sp,48
  3c:	00008067          	ret

00000040 <lbu_inline>:
  40:	fd010113          	addi	sp,sp,-48
  44:	02812623          	sw	s0,44(sp)
  48:	03010413          	addi	s0,sp,48
  4c:	fca42e23          	sw	a0,-36(s0)
  50:	fdc42783          	lw	a5,-36(s0)
  54:	0007c783          	lbu	a5,0(a5)
  58:	fef42623          	sw	a5,-20(s0)
  5c:	fec42783          	lw	a5,-20(s0)
  60:	00078513          	mv	a0,a5
  64:	02c12403          	lw	s0,44(sp)
  68:	03010113          	addi	sp,sp,48
  6c:	00008067          	ret

00000070 <main>:
  70:	fd010113          	addi	sp,sp,-48
  74:	02112623          	sw	ra,44(sp)
  78:	02812423          	sw	s0,40(sp)
  7c:	03010413          	addi	s0,sp,48
  80:	000027b7          	lui	a5,0x2
  84:	fff00713          	li	a4,-1
  88:	00e78023          	sb	a4,0(a5) # 2000 <gbuf>
  8c:	000027b7          	lui	a5,0x2
  90:	00078793          	mv	a5,a5
  94:	03200713          	li	a4,50
  98:	00e780a3          	sb	a4,1(a5) # 2001 <gbuf+0x1>
  9c:	000027b7          	lui	a5,0x2
  a0:	fc800713          	li	a4,-56
  a4:	00e78223          	sb	a4,4(a5) # 2004 <ubuf>
  a8:	000027b7          	lui	a5,0x2
  ac:	00478793          	addi	a5,a5,4 # 2004 <ubuf>
  b0:	03200713          	li	a4,50
  b4:	00e780a3          	sb	a4,1(a5)
  b8:	000027b7          	lui	a5,0x2
  bc:	00078513          	mv	a0,a5
  c0:	f51ff0ef          	jal	ra,10 <lb_inline>
  c4:	fea42423          	sw	a0,-24(s0)
  c8:	000027b7          	lui	a5,0x2
  cc:	00178513          	addi	a0,a5,1 # 2001 <gbuf+0x1>
  d0:	f41ff0ef          	jal	ra,10 <lb_inline>
  d4:	fea42223          	sw	a0,-28(s0)
  d8:	000027b7          	lui	a5,0x2
  dc:	00478513          	addi	a0,a5,4 # 2004 <ubuf>
  e0:	f61ff0ef          	jal	ra,40 <lbu_inline>
  e4:	fea42023          	sw	a0,-32(s0)
  e8:	000027b7          	lui	a5,0x2
  ec:	00578513          	addi	a0,a5,5 # 2005 <ubuf+0x1>
  f0:	f51ff0ef          	jal	ra,40 <lbu_inline>
  f4:	fca42e23          	sw	a0,-36(s0)
  f8:	fe042623          	sw	zero,-20(s0)
  fc:	fe842703          	lw	a4,-24(s0)
 100:	fff00793          	li	a5,-1
 104:	00f71863          	bne	a4,a5,114 <main+0xa4>
 108:	fec42783          	lw	a5,-20(s0)
 10c:	00a78793          	addi	a5,a5,10
 110:	fef42623          	sw	a5,-20(s0)
 114:	fe442703          	lw	a4,-28(s0)
 118:	03200793          	li	a5,50
 11c:	00f71863          	bne	a4,a5,12c <main+0xbc>
 120:	fec42783          	lw	a5,-20(s0)
 124:	01478793          	addi	a5,a5,20
 128:	fef42623          	sw	a5,-20(s0)
 12c:	fe042703          	lw	a4,-32(s0)
 130:	0c800793          	li	a5,200
 134:	00f71863          	bne	a4,a5,144 <main+0xd4>
 138:	fec42783          	lw	a5,-20(s0)
 13c:	01e78793          	addi	a5,a5,30
 140:	fef42623          	sw	a5,-20(s0)
 144:	fdc42703          	lw	a4,-36(s0)
 148:	03200793          	li	a5,50
 14c:	00f71863          	bne	a4,a5,15c <main+0xec>
 150:	fec42783          	lw	a5,-20(s0)
 154:	02878793          	addi	a5,a5,40
 158:	fef42623          	sw	a5,-20(s0)
 15c:	fec42783          	lw	a5,-20(s0)
 160:	00078513          	mv	a0,a5
 164:	02c12083          	lw	ra,44(sp)
 168:	02812403          	lw	s0,40(sp)
 16c:	03010113          	addi	sp,sp,48
 170:	00008067          	ret
