#!/usr/bin/env python3
# bcp_generate.py - 生成对称双嵌段共聚物初始结构

import numpy as np
import random

# 参数设置
n_chains = 200          # 链数量
n_beads = 40            # 每条链的珠子数
n_A = 20                # A嵌段长度
n_B = 20                # B嵌段长度
box_size = 50.0         # 初始盒子大小
spacing = 1.0           # 珠子间初始间距

# 创建原子数据
atoms = []
bonds = []
angles = []

atom_id = 1
bond_id = 1
angle_id = 1

# 计算链的初始位置
chain_positions = []
for i in range(n_chains):
    x0 = (i % 10) * 5.0 + 2.5
    y0 = ((i // 10) % 10) * 5.0 + 2.5
    z0 = (i // 100) * 5.0 + 2.5
    chain_positions.append([x0, y0, z0])

# 生成每条链
for chain_idx in range(n_chains):
    # 链的起始位置
    start_pos = chain_positions[chain_idx]
    
    # 生成第一个珠子（A嵌段）
    atom_type = 1  # A嵌段
    atoms.append([atom_id, chain_idx+1, atom_type, *start_pos])
    
    # 生成A嵌段的其余珠子
    for i in range(1, n_A):
        # 简单立方排列，后续会通过能量最小化优化
        pos = [
            start_pos[0] + i * spacing,
            start_pos[1],
            start_pos[2]
        ]
        atom_id += 1
        atoms.append([atom_id, chain_idx+1, atom_type, *pos])
        
        # 添加键
        bonds.append([bond_id, 1, atom_id-1, atom_id])
        bond_id += 1
    
    # 生成B嵌段
    for i in range(n_B):
        atom_type = 2  # B嵌段
        pos = [
            start_pos[0] + (n_A + i) * spacing,
            start_pos[1],
            start_pos[2]
        ]
        atom_id += 1
        atoms.append([atom_id, chain_idx+1, atom_type, *pos])
        
        # 添加键（最后一个A到第一个B，以及B内部）
        if i == 0:
            # A-B键
            bonds.append([bond_id, 1, atom_id-1, atom_id])
            bond_id += 1
        else:
            # B-B键
            bonds.append([bond_id, 1, atom_id-1, atom_id])
            bond_id += 1
    
    # 添加角度（每三个连续原子）
    for i in range(1, n_beads-1):
        angles.append([angle_id, 1, i+chain_idx*n_beads, 
                      i+1+chain_idx*n_beads, 
                      i+2+chain_idx*n_beads])
        angle_id += 1

# 写入LAMMPS数据文件
with open('bcp.data', 'w') as f:
    # 文件头
    f.write(f"LAMMPS data file for A-B Diblock Copolymer\n\n")
    f.write(f"{len(atoms)} atoms\n")
    f.write(f"{len(bonds)} bonds\n")
    f.write(f"{len(angles)} angles\n")
    f.write(f"0 dihedrals\n")
    f.write(f"0 impropers\n\n")
    
    f.write(f"2 atom types\n")
    f.write(f"1 bond types\n")
    f.write(f"1 angle types\n\n")
    
    # 盒子边界
    f.write(f"0.0 {box_size} xlo xhi\n")
    f.write(f"0.0 {box_size} ylo yhi\n")
    f.write(f"0.0 {box_size} zlo zhi\n\n")
    
    # 质量
    f.write("Masses\n\n")
    f.write("1 1.0\n")
    f.write("2 1.0\n\n")
    
    # 原子数据
    f.write("Atoms\n\n")
    for atom in atoms:
        f.write(f"{atom[0]} {atom[1]} {atom[2]} 0.0 {atom[3]:.6f} {atom[4]:.6f} {atom[5]:.6f}\n")
    
    # 键数据
    f.write("\nBonds\n\n")
    for bond in bonds:
        f.write(f"{bond[0]} {bond[1]} {bond[2]} {bond[3]}\n")
    
    # 角度数据
    f.write("\nAngles\n\n")
    for angle in angles:
        f.write(f"{angle[0]} {angle[1]} {angle[2]} {angle[3]} {angle[4]}\n")

print(f"Generated bcp.data with {len(atoms)} atoms, {len(bonds)} bonds, {len(angles)} angles")
print(f"System contains {n_chains} chains of A{20}-B{20} diblock copolymer")