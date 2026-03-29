#!/usr/bin/env python3
"""
生成高分子熔体初始构型：100条链，每条50个beads
目标密度: 0.85
总原子数: 5000
使用简单随机行走算法生成初始构型
"""

import numpy as np
import math

# 系统参数
num_chains = 100
chain_length = 50
num_atoms = num_chains * chain_length
density = 0.85

# 计算盒子尺寸
volume = num_atoms / density
L = volume ** (1.0/3.0)
print(f"盒子尺寸: {L:.4f}")
print(f"体积: {volume:.4f}")
print(f"原子数: {num_atoms}")

# 设置随机种子
np.random.seed(12345)

# 生成链的起始位置（均匀分布在盒子中）
chain_starts = np.random.rand(num_chains, 3) * (L - 5.0) + 2.5

# 生成高分子链（自回避随机行走）
atoms = []
bonds = []
atom_id = 1
bond_id = 1

# 键长（接近平衡距离）
bond_length = 0.97

for chain_idx in range(num_chains):
    # 第一条链的起始位置
    start_pos = chain_starts[chain_idx]
    atoms.append([atom_id, 1, 1, 0, start_pos[0], start_pos[1], start_pos[2]])
    
    # 存储当前链的所有原子位置用于碰撞检测
    chain_positions = [start_pos.copy()]
    prev_pos = start_pos.copy()
    atom_id += 1
    
    for bead_idx in range(1, chain_length):
        # 生成新位置（随机方向）
        max_attempts = 1000
        placed = False
        
        for attempt in range(max_attempts):
            # 随机单位向量
            theta = 2 * math.pi * np.random.rand()
            phi = math.pi * np.random.rand()
            dx = bond_length * math.sin(phi) * math.cos(theta)
            dy = bond_length * math.sin(phi) * math.sin(theta)
            dz = bond_length * math.cos(phi)
            
            new_pos = prev_pos + np.array([dx, dy, dz])
            
            # 周期性边界条件处理
            new_pos = np.mod(new_pos, L)
            
            # 检查与同一链其他原子的距离
            too_close = False
            for pos in chain_positions:
                # 计算最小镜像距离
                delta = new_pos - pos
                delta = delta - np.round(delta/L) * L
                dist = np.sqrt(np.sum(delta**2))
                
                if dist < 0.8:  # 最小间距阈值
                    too_close = True
                    break
            
            if not too_close:
                # 检查与其他链的距离（简化版本，只检查最近的几个原子）
                other_too_close = False
                if len(atoms) > 100:  # 如果已经有其他链的原子
                    # 随机检查20个现有原子
                    check_indices = np.random.choice(len(atoms), min(20, len(atoms)), replace=False)
                    for idx in check_indices:
                        other_pos = np.array(atoms[idx][4:7])
                        delta = new_pos - other_pos
                        delta = delta - np.round(delta/L) * L
                        dist = np.sqrt(np.sum(delta**2))
                        
                        if dist < 0.8:
                            other_too_close = True
                            break
                
                if not other_too_close:
                    # 添加原子和键
                    atoms.append([atom_id, 1, 1, 0, 
                                 new_pos[0], new_pos[1], new_pos[2]])
                    bonds.append([bond_id, 1, atom_id-1, atom_id])
                    
                    chain_positions.append(new_pos.copy())
                    prev_pos = new_pos.copy()
                    atom_id += 1
                    bond_id += 1
                    placed = True
                    break
        
        if not placed:
            # 如果无法放置，使用随机位置
            new_pos = np.random.rand(3) * (L - 2.0) + 1.0
            atoms.append([atom_id, 1, 1, 0, 
                         new_pos[0], new_pos[1], new_pos[2]])
            bonds.append([bond_id, 1, atom_id-1, atom_id])
            
            chain_positions.append(new_pos.copy())
            prev_pos = new_pos.copy()
            atom_id += 1
            bond_id += 1

print(f"生成的原子数: {len(atoms)}")
print(f"生成的键数: {len(bonds)}")

# 写入LAMMPS data文件
with open('melt.data', 'w') as f:
    f.write(f"LAMMPS data file for polymer melt\n\n")
    
    f.write(f"{len(atoms)} atoms\n")
    f.write(f"{len(bonds)} bonds\n")
    f.write(f"0 angles\n")
    f.write(f"0 dihedrals\n")
    f.write(f"0 impropers\n\n")
    
    f.write(f"1 atom types\n")
    f.write(f"1 bond types\n")
    f.write(f"0 angle types\n")
    f.write(f"0 dihedral types\n")
    f.write(f"0 improper types\n\n")
    
    f.write(f"0.0 {L:.4f} xlo xhi\n")
    f.write(f"0.0 {L:.4f} ylo yhi\n")
    f.write(f"0.0 {L:.4f} zlo zhi\n\n")
    
    f.write("Masses\n\n")
    f.write(f"1 1.0\n\n")
    
    f.write("Atoms # full\n\n")
    for atom in atoms:
        f.write(f"{atom[0]} {atom[1]} {atom[2]} {atom[3]} {atom[4]:.6f} {atom[5]:.6f} {atom[6]:.6f}\n")
    
    f.write("\nBonds\n\n")
    for bond in bonds:
        f.write(f"{bond[0]} {bond[1]} {bond[2]} {bond[3]}\n")

print("已生成 melt.data 文件")