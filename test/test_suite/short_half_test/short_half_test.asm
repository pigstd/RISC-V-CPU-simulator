
/home/louhao/System-2025/RISC-V-CPU-simulator/test/test_suite/short_half_test/short_half_test.elf:     file format elf32-littleriscv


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
  88:	06400713          	li	a4,100
  8c:	00e79023          	sh	a4,0(a5) # 2000 <sbuf>
  90:	000027b7          	lui	a5,0x2
  94:	00078793          	mv	a5,a5
  98:	f3800713          	li	a4,-200
  9c:	00e79123          	sh	a4,2(a5) # 2002 <sbuf+0x2>
  a0:	000027b7          	lui	a5,0x2
  a4:	00078793          	mv	a5,a5
  a8:	12c00713          	li	a4,300
  ac:	00e79223          	sh	a4,4(a5) # 2004 <sbuf+0x4>
  b0:	000027b7          	lui	a5,0x2
  b4:	00878793          	addi	a5,a5,8 # 2008 <ubuf>
  b8:	3e800713          	li	a4,1000
  bc:	00e79023          	sh	a4,0(a5)
  c0:	000027b7          	lui	a5,0x2
  c4:	00878793          	addi	a5,a5,8 # 2008 <ubuf>
  c8:	ffffa737          	lui	a4,0xffffa
  cc:	c4070713          	addi	a4,a4,-960 # ffff9c40 <ubuf+0xffff7c38>
  d0:	00e79123          	sh	a4,2(a5)
  d4:	000027b7          	lui	a5,0x2
  d8:	00878793          	addi	a5,a5,8 # 2008 <ubuf>
  dc:	1f400713          	li	a4,500
  e0:	00e79223          	sh	a4,4(a5)
  e4:	000027b7          	lui	a5,0x2
  e8:	00078513          	mv	a0,a5
  ec:	f25ff0ef          	jal	ra,10 <lh_inline>
  f0:	fea42423          	sw	a0,-24(s0)
  f4:	000027b7          	lui	a5,0x2
  f8:	00278513          	addi	a0,a5,2 # 2002 <sbuf+0x2>
  fc:	f15ff0ef          	jal	ra,10 <lh_inline>
 100:	fea42223          	sw	a0,-28(s0)
 104:	000027b7          	lui	a5,0x2
 108:	00478513          	addi	a0,a5,4 # 2004 <sbuf+0x4>
 10c:	f05ff0ef          	jal	ra,10 <lh_inline>
 110:	fea42023          	sw	a0,-32(s0)
 114:	000027b7          	lui	a5,0x2
 118:	00878513          	addi	a0,a5,8 # 2008 <ubuf>
 11c:	f25ff0ef          	jal	ra,40 <lhu_inline>
 120:	fca42e23          	sw	a0,-36(s0)
 124:	000027b7          	lui	a5,0x2
 128:	00a78513          	addi	a0,a5,10 # 200a <ubuf+0x2>
 12c:	f15ff0ef          	jal	ra,40 <lhu_inline>
 130:	fca42c23          	sw	a0,-40(s0)
 134:	000027b7          	lui	a5,0x2
 138:	00c78513          	addi	a0,a5,12 # 200c <ubuf+0x4>
 13c:	f05ff0ef          	jal	ra,40 <lhu_inline>
 140:	fca42a23          	sw	a0,-44(s0)
 144:	fe042623          	sw	zero,-20(s0)
 148:	fe842703          	lw	a4,-24(s0)
 14c:	06400793          	li	a5,100
 150:	00f71863          	bne	a4,a5,160 <main+0xf0>
 154:	fec42783          	lw	a5,-20(s0)
 158:	00a78793          	addi	a5,a5,10
 15c:	fef42623          	sw	a5,-20(s0)
 160:	fe442703          	lw	a4,-28(s0)
 164:	f3800793          	li	a5,-200
 168:	00f71863          	bne	a4,a5,178 <main+0x108>
 16c:	fec42783          	lw	a5,-20(s0)
 170:	01478793          	addi	a5,a5,20
 174:	fef42623          	sw	a5,-20(s0)
 178:	fe042703          	lw	a4,-32(s0)
 17c:	12c00793          	li	a5,300
 180:	00f71863          	bne	a4,a5,190 <main+0x120>
 184:	fec42783          	lw	a5,-20(s0)
 188:	01e78793          	addi	a5,a5,30
 18c:	fef42623          	sw	a5,-20(s0)
 190:	fdc42703          	lw	a4,-36(s0)
 194:	3e800793          	li	a5,1000
 198:	00f71863          	bne	a4,a5,1a8 <main+0x138>
 19c:	fec42783          	lw	a5,-20(s0)
 1a0:	00f78793          	addi	a5,a5,15
 1a4:	fef42623          	sw	a5,-20(s0)
 1a8:	fd842703          	lw	a4,-40(s0)
 1ac:	0000a7b7          	lui	a5,0xa
 1b0:	c4078793          	addi	a5,a5,-960 # 9c40 <ubuf+0x7c38>
 1b4:	00f71863          	bne	a4,a5,1c4 <main+0x154>
 1b8:	fec42783          	lw	a5,-20(s0)
 1bc:	01978793          	addi	a5,a5,25
 1c0:	fef42623          	sw	a5,-20(s0)
 1c4:	fd442703          	lw	a4,-44(s0)
 1c8:	1f400793          	li	a5,500
 1cc:	00f71863          	bne	a4,a5,1dc <main+0x16c>
 1d0:	fec42783          	lw	a5,-20(s0)
 1d4:	03278793          	addi	a5,a5,50
 1d8:	fef42623          	sw	a5,-20(s0)
 1dc:	fec42783          	lw	a5,-20(s0)
 1e0:	00078513          	mv	a0,a5
 1e4:	02c12083          	lw	ra,44(sp)
 1e8:	02812403          	lw	s0,40(sp)
 1ec:	03010113          	addi	sp,sp,48
 1f0:	00008067          	ret
