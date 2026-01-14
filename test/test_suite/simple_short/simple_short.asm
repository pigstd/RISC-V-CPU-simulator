
/home/louhao/System-2025/RISC-V-CPU-simulator/test/test_suite/simple_short/simple_short.elf:     file format elf32-littleriscv


Disassembly of section .text:

00000000 <_start>:
   0:	00020137          	lui	sp,0x20
   4:	06c000ef          	jal	ra,70 <main>
   8:	00100073          	ebreak

0000000c <__main_loop>:
   c:	0000006f          	j	c <__main_loop>

00000010 <lh_inline>:
  10:	fd010113          	addi	sp,sp,-48 # 1ffd0 <ubuf+0x1dfc8>
  14:	02812623          	sw	s0,44(sp)
  18:	03010413          	addi	s0,sp,48
  1c:	fca42e23          	sw	a0,-36(s0)
  20:	fdc42783          	lw	a5,-36(s0)
  24:	00079783          	lh	a5,0(a5)
  28:	fef42623          	sw	a5,-20(s0)
  2c:	fec42783          	lw	a5,-20(s0)
  30:	00078513          	mv	a0,a5
  34:	02c12403          	lw	s0,44(sp)
  38:	03010113          	addi	sp,sp,48
  3c:	00008067          	ret

00000040 <lhu_inline>:
  40:	fd010113          	addi	sp,sp,-48
  44:	02812623          	sw	s0,44(sp)
  48:	03010413          	addi	s0,sp,48
  4c:	fca42e23          	sw	a0,-36(s0)
  50:	fdc42783          	lw	a5,-36(s0)
  54:	0007d783          	lhu	a5,0(a5)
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
  84:	00078793          	mv	a5,a5
  88:	fff00713          	li	a4,-1
  8c:	00e79023          	sh	a4,0(a5) # 2000 <gbuf>
  90:	000027b7          	lui	a5,0x2
  94:	00078793          	mv	a5,a5
  98:	06400713          	li	a4,100
  9c:	00e79123          	sh	a4,2(a5) # 2002 <gbuf+0x2>
  a0:	000027b7          	lui	a5,0x2
  a4:	00878793          	addi	a5,a5,8 # 2008 <ubuf>
  a8:	fffff737          	lui	a4,0xfffff
  ac:	a6070713          	addi	a4,a4,-1440 # ffffea60 <ubuf+0xffffca58>
  b0:	00e79023          	sh	a4,0(a5)
  b4:	000027b7          	lui	a5,0x2
  b8:	00878793          	addi	a5,a5,8 # 2008 <ubuf>
  bc:	06400713          	li	a4,100
  c0:	00e79123          	sh	a4,2(a5)
  c4:	000027b7          	lui	a5,0x2
  c8:	00078513          	mv	a0,a5
  cc:	f45ff0ef          	jal	ra,10 <lh_inline>
  d0:	fea42423          	sw	a0,-24(s0)
  d4:	000027b7          	lui	a5,0x2
  d8:	00278513          	addi	a0,a5,2 # 2002 <gbuf+0x2>
  dc:	f35ff0ef          	jal	ra,10 <lh_inline>
  e0:	fea42223          	sw	a0,-28(s0)
  e4:	000027b7          	lui	a5,0x2
  e8:	00878513          	addi	a0,a5,8 # 2008 <ubuf>
  ec:	f55ff0ef          	jal	ra,40 <lhu_inline>
  f0:	fea42023          	sw	a0,-32(s0)
  f4:	000027b7          	lui	a5,0x2
  f8:	00a78513          	addi	a0,a5,10 # 200a <ubuf+0x2>
  fc:	f45ff0ef          	jal	ra,40 <lhu_inline>
 100:	fca42e23          	sw	a0,-36(s0)
 104:	fe042623          	sw	zero,-20(s0)
 108:	fe842703          	lw	a4,-24(s0)
 10c:	fff00793          	li	a5,-1
 110:	00f71863          	bne	a4,a5,120 <main+0xb0>
 114:	fec42783          	lw	a5,-20(s0)
 118:	00a78793          	addi	a5,a5,10
 11c:	fef42623          	sw	a5,-20(s0)
 120:	fe442703          	lw	a4,-28(s0)
 124:	06400793          	li	a5,100
 128:	00f71863          	bne	a4,a5,138 <main+0xc8>
 12c:	fec42783          	lw	a5,-20(s0)
 130:	01478793          	addi	a5,a5,20
 134:	fef42623          	sw	a5,-20(s0)
 138:	fe042703          	lw	a4,-32(s0)
 13c:	0000f7b7          	lui	a5,0xf
 140:	a6078793          	addi	a5,a5,-1440 # ea60 <ubuf+0xca58>
 144:	00f71863          	bne	a4,a5,154 <main+0xe4>
 148:	fec42783          	lw	a5,-20(s0)
 14c:	01e78793          	addi	a5,a5,30
 150:	fef42623          	sw	a5,-20(s0)
 154:	fdc42703          	lw	a4,-36(s0)
 158:	06400793          	li	a5,100
 15c:	00f71863          	bne	a4,a5,16c <main+0xfc>
 160:	fec42783          	lw	a5,-20(s0)
 164:	02878793          	addi	a5,a5,40
 168:	fef42623          	sw	a5,-20(s0)
 16c:	fec42783          	lw	a5,-20(s0)
 170:	00078513          	mv	a0,a5
 174:	02c12083          	lw	ra,44(sp)
 178:	02812403          	lw	s0,40(sp)
 17c:	03010113          	addi	sp,sp,48
 180:	00008067          	ret
