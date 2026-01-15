
/home/louhao/System-2025/RISC-V-CPU-simulator/test/test_suite/char_byte_test/char_byte_test.elf:     file format elf32-littleriscv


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
  84:	00a00713          	li	a4,10
  88:	00e78023          	sb	a4,0(a5) # 2000 <sbuf>
  8c:	000027b7          	lui	a5,0x2
  90:	00078793          	mv	a5,a5
  94:	fec00713          	li	a4,-20
  98:	00e780a3          	sb	a4,1(a5) # 2001 <sbuf+0x1>
  9c:	000027b7          	lui	a5,0x2
  a0:	00078793          	mv	a5,a5
  a4:	01e00713          	li	a4,30
  a8:	00e78123          	sb	a4,2(a5) # 2002 <sbuf+0x2>
  ac:	000027b7          	lui	a5,0x2
  b0:	06400713          	li	a4,100
  b4:	00e78223          	sb	a4,4(a5) # 2004 <ubuf>
  b8:	000027b7          	lui	a5,0x2
  bc:	00478793          	addi	a5,a5,4 # 2004 <ubuf>
  c0:	fc800713          	li	a4,-56
  c4:	00e780a3          	sb	a4,1(a5)
  c8:	000027b7          	lui	a5,0x2
  cc:	00478793          	addi	a5,a5,4 # 2004 <ubuf>
  d0:	03200713          	li	a4,50
  d4:	00e78123          	sb	a4,2(a5)
  d8:	000027b7          	lui	a5,0x2
  dc:	00078513          	mv	a0,a5
  e0:	f31ff0ef          	jal	ra,10 <lb_inline>
  e4:	fea42423          	sw	a0,-24(s0)
  e8:	000027b7          	lui	a5,0x2
  ec:	00178513          	addi	a0,a5,1 # 2001 <sbuf+0x1>
  f0:	f21ff0ef          	jal	ra,10 <lb_inline>
  f4:	fea42223          	sw	a0,-28(s0)
  f8:	000027b7          	lui	a5,0x2
  fc:	00278513          	addi	a0,a5,2 # 2002 <sbuf+0x2>
 100:	f11ff0ef          	jal	ra,10 <lb_inline>
 104:	fea42023          	sw	a0,-32(s0)
 108:	000027b7          	lui	a5,0x2
 10c:	00478513          	addi	a0,a5,4 # 2004 <ubuf>
 110:	f31ff0ef          	jal	ra,40 <lbu_inline>
 114:	fca42e23          	sw	a0,-36(s0)
 118:	000027b7          	lui	a5,0x2
 11c:	00578513          	addi	a0,a5,5 # 2005 <ubuf+0x1>
 120:	f21ff0ef          	jal	ra,40 <lbu_inline>
 124:	fca42c23          	sw	a0,-40(s0)
 128:	000027b7          	lui	a5,0x2
 12c:	00678513          	addi	a0,a5,6 # 2006 <ubuf+0x2>
 130:	f11ff0ef          	jal	ra,40 <lbu_inline>
 134:	fca42a23          	sw	a0,-44(s0)
 138:	fe042623          	sw	zero,-20(s0)
 13c:	fe842703          	lw	a4,-24(s0)
 140:	00a00793          	li	a5,10
 144:	00f71863          	bne	a4,a5,154 <main+0xe4>
 148:	fec42783          	lw	a5,-20(s0)
 14c:	00a78793          	addi	a5,a5,10
 150:	fef42623          	sw	a5,-20(s0)
 154:	fe442703          	lw	a4,-28(s0)
 158:	fec00793          	li	a5,-20
 15c:	00f71863          	bne	a4,a5,16c <main+0xfc>
 160:	fec42783          	lw	a5,-20(s0)
 164:	01478793          	addi	a5,a5,20
 168:	fef42623          	sw	a5,-20(s0)
 16c:	fe042703          	lw	a4,-32(s0)
 170:	01e00793          	li	a5,30
 174:	00f71863          	bne	a4,a5,184 <main+0x114>
 178:	fec42783          	lw	a5,-20(s0)
 17c:	01e78793          	addi	a5,a5,30
 180:	fef42623          	sw	a5,-20(s0)
 184:	fdc42703          	lw	a4,-36(s0)
 188:	06400793          	li	a5,100
 18c:	00f71863          	bne	a4,a5,19c <main+0x12c>
 190:	fec42783          	lw	a5,-20(s0)
 194:	00f78793          	addi	a5,a5,15
 198:	fef42623          	sw	a5,-20(s0)
 19c:	fd842703          	lw	a4,-40(s0)
 1a0:	0c800793          	li	a5,200
 1a4:	00f71863          	bne	a4,a5,1b4 <main+0x144>
 1a8:	fec42783          	lw	a5,-20(s0)
 1ac:	01978793          	addi	a5,a5,25
 1b0:	fef42623          	sw	a5,-20(s0)
 1b4:	fd442703          	lw	a4,-44(s0)
 1b8:	03200793          	li	a5,50
 1bc:	00f71863          	bne	a4,a5,1cc <main+0x15c>
 1c0:	fec42783          	lw	a5,-20(s0)
 1c4:	03278793          	addi	a5,a5,50
 1c8:	fef42623          	sw	a5,-20(s0)
 1cc:	fec42783          	lw	a5,-20(s0)
 1d0:	00078513          	mv	a0,a5
 1d4:	02c12083          	lw	ra,44(sp)
 1d8:	02812403          	lw	s0,40(sp)
 1dc:	03010113          	addi	sp,sp,48
 1e0:	00008067          	ret
