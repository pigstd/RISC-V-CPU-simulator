
/home/louhao/System-2025/RISC-V-CPU-simulator/test/test_suite/lb_only/lb_only.elf:     file format elf32-littleriscv


Disassembly of section .text:

00000000 <_start>:
   0:	00020137          	lui	sp,0x20
   4:	06c000ef          	jal	ra,70 <main>
   8:	00100073          	ebreak

0000000c <__main_loop>:
   c:	0000006f          	j	c <__main_loop>

00000010 <lb_inline>:
  10:	fd010113          	addi	sp,sp,-48 # 1ffd0 <word_data+0x1dfd0>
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
  84:	807f3737          	lui	a4,0x807f3
  88:	21170713          	addi	a4,a4,529 # 807f3211 <word_data+0x807f1211>
  8c:	00e7a023          	sw	a4,0(a5) # 2000 <word_data>
  90:	000027b7          	lui	a5,0x2
  94:	00078793          	mv	a5,a5
  98:	fef42423          	sw	a5,-24(s0)
  9c:	fe842503          	lw	a0,-24(s0)
  a0:	f71ff0ef          	jal	ra,10 <lb_inline>
  a4:	fea42223          	sw	a0,-28(s0)
  a8:	fe842783          	lw	a5,-24(s0)
  ac:	00178793          	addi	a5,a5,1 # 2001 <word_data+0x1>
  b0:	00078513          	mv	a0,a5
  b4:	f5dff0ef          	jal	ra,10 <lb_inline>
  b8:	fea42023          	sw	a0,-32(s0)
  bc:	fe842783          	lw	a5,-24(s0)
  c0:	00278793          	addi	a5,a5,2
  c4:	00078513          	mv	a0,a5
  c8:	f49ff0ef          	jal	ra,10 <lb_inline>
  cc:	fca42e23          	sw	a0,-36(s0)
  d0:	fe842783          	lw	a5,-24(s0)
  d4:	00378793          	addi	a5,a5,3
  d8:	00078513          	mv	a0,a5
  dc:	f35ff0ef          	jal	ra,10 <lb_inline>
  e0:	fca42c23          	sw	a0,-40(s0)
  e4:	fe842783          	lw	a5,-24(s0)
  e8:	00378793          	addi	a5,a5,3
  ec:	00078513          	mv	a0,a5
  f0:	f51ff0ef          	jal	ra,40 <lbu_inline>
  f4:	fca42a23          	sw	a0,-44(s0)
  f8:	fe042623          	sw	zero,-20(s0)
  fc:	fe442703          	lw	a4,-28(s0)
 100:	01100793          	li	a5,17
 104:	00f71863          	bne	a4,a5,114 <main+0xa4>
 108:	fec42783          	lw	a5,-20(s0)
 10c:	00178793          	addi	a5,a5,1
 110:	fef42623          	sw	a5,-20(s0)
 114:	fe042703          	lw	a4,-32(s0)
 118:	03200793          	li	a5,50
 11c:	00f71863          	bne	a4,a5,12c <main+0xbc>
 120:	fec42783          	lw	a5,-20(s0)
 124:	00278793          	addi	a5,a5,2
 128:	fef42623          	sw	a5,-20(s0)
 12c:	fdc42703          	lw	a4,-36(s0)
 130:	07f00793          	li	a5,127
 134:	00f71863          	bne	a4,a5,144 <main+0xd4>
 138:	fec42783          	lw	a5,-20(s0)
 13c:	00478793          	addi	a5,a5,4
 140:	fef42623          	sw	a5,-20(s0)
 144:	fd842703          	lw	a4,-40(s0)
 148:	f8000793          	li	a5,-128
 14c:	00f71863          	bne	a4,a5,15c <main+0xec>
 150:	fec42783          	lw	a5,-20(s0)
 154:	00878793          	addi	a5,a5,8
 158:	fef42623          	sw	a5,-20(s0)
 15c:	fd442703          	lw	a4,-44(s0)
 160:	08000793          	li	a5,128
 164:	00f71863          	bne	a4,a5,174 <main+0x104>
 168:	fec42783          	lw	a5,-20(s0)
 16c:	01078793          	addi	a5,a5,16
 170:	fef42623          	sw	a5,-20(s0)
 174:	fec42783          	lw	a5,-20(s0)
 178:	00078513          	mv	a0,a5
 17c:	02c12083          	lw	ra,44(sp)
 180:	02812403          	lw	s0,40(sp)
 184:	03010113          	addi	sp,sp,48
 188:	00008067          	ret
