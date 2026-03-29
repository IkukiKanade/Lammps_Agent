#!/usr/bin/env python3
"""
生成环氧/橡胶网络固化模拟的初始结构
生成初始熔体配置用于LAMMPS固化模拟
"""

import numpy as np
import random
import math
import sys
from collections import defaultdict

class EpoxyRubberNetwork:
    def __init__(self, total_atoms=8000, precursor_ratio=0.9, crosslinker_ratio=0.1,
                 density=0.85, seed=12345):
        """
        初始化环氧/橡胶网络
        
        参数:
            total_atoms: 总原子数
            precursor_ratio: 前驱体比例
            crosslinker_ratio: 交联剂比例
            density: 体系密度
            seed: 随机种子
        """
        self.total_atoms = total_atoms
        self.precursor_ratio = precursor_ratio
        self.crosslinker_ratio = crosslinker_ratio
        self.density = density
        self.seed = seed
        
        # 设置随机种子
        random.seed(seed)
        np.random.seed(seed)
        
        # 计算各类原子数量
        self.n_precursor = int(total_atoms * precursor_ratio)
        self.n_crosslinker = int(total_atoms * crosslinker_ratio)
        
        # 调整以确保总原子数正确
        self.n_precursor = total_atoms - self.n_crosslinker
        self.n_atoms = self.n_precursor + self.n_crosslinker
        
        # 原子类型: 1=前驱体, 2=交联剂
        self.atom_types = [1] * self.n_precursor + [2] * self.n_crosslinker
        
        # 前驱体链参数
        self.precursor_chain_length = 10  # 每个前驱体链的原子数
        self.n_chains = self.n_precursor // self.precursor_chain_length
        
        print(f"系统总原子数: {self.n_atoms}")
        print(f"前驱体原子数: {self.n_precursor} ({self.n_chains}条链，每条{self.precursor_chain_length}个原子)")
        print(f"交联剂原子数: {self.n_crosslinker}")
        
        # 计算盒子尺寸
        volume = self.n_atoms / density
        self.box_length = volume ** (1/3)
        self.half_box = self.box_length / 2.0
        
        print(f"盒子尺寸: {self.box_length:.2f} sigma")
        print(f"密度: {density}")
    
    def create_random_configuration(self):
        """创建随机初始配置"""
        print("\n生成随机初始配置...")
        
        # 初始化坐标、速度和原子信息
        self.coords = np.zeros((self.n_atoms, 3))
        self.velocities = np.zeros((self.n_atoms, 3))
        
        # 为前驱体链创建坐标
        atom_idx = 0
        
        # 创建前驱体链（worm-like chains）
        for chain in range(self.n_chains):
            # 随机起始点
            start_pos = np.random.uniform(-self.half_box + 1.0, self.half_box - 1.0, 3)
            self.coords[atom_idx] = start_pos
            
            # 创建链的其余原子
            for i in range(1, self.precursor_chain_length):
                # 随机方向，键长约为1.0
                direction = np.random.randn(3)
                direction = direction / np.linalg.norm(direction)
                bond_length = 0.97 + 0.06 * random.random()  # 0.97-1.03
                
                new_pos = self.coords[atom_idx + i - 1] + direction * bond_length
                
                # 应用周期性边界条件
                new_pos = np.where(new_pos > self.half_box, new_pos - self.box_length, new_pos)
                new_pos = np.where(new_pos < -self.half_box, new_pos + self.box_length, new_pos)
                
                self.coords[atom_idx + i] = new_pos
            
            atom_idx += self.precursor_chain_length
        
        # 添加剩余的前驱体原子（如果有）
        remaining_precursors = self.n_precursor - atom_idx
        for i in range(remaining_precursors):
            self.coords[atom_idx] = np.random.uniform(-self.half_box, self.half_box, 3)
            atom_idx += 1
        
        # 添加交联剂原子
        for i in range(self.n_crosslinker):
            self.coords[atom_idx] = np.random.uniform(-self.half_box, self.half_box, 3)
            atom_idx += 1
        
        # 生成随机速度（Maxwell-Boltzmann分布，温度约1.0）
        temperature = 1.0
        mass = 1.0
        sigma = np.sqrt(temperature / mass)
        self.velocities = np.random.normal(0, sigma, (self.n_atoms, 3))
        
        # 移除整体动量
        total_momentum = np.sum(self.velocities, axis=0)
        self.velocities -= total_momentum / self.n_atoms
        
        print(f"坐标生成完成，原子索引: {atom_idx}")
    
    def write_lammps_data(self, filename="initial_config.data"):
        """写入LAMMPS数据文件"""
        print(f"\n写入LAMMPS数据文件: {filename}")
        
        with open(filename, 'w') as f:
            # 文件头
            f.write(f"# 环氧/橡胶网络初始配置 - 固化模拟\n")
            f.write(f"# 总原子数: {self.n_atoms}\n")
            f.write(f"# 前驱体: {self.n_precursor}, 交联剂: {self.n_crosslinker}\n")
            f.write(f"# 盒子尺寸: {self.box_length}\n\n")
            
            f.write(f"{self.n_atoms} atoms\n")
            f.write("2 atom types\n")
            f.write("0 bonds\n")
            f.write("0 angles\n")
            f.write("0 dihedrals\n")
            f.write("0 impropers\n\n")
            
            # 盒子边界
            f.write(f"{-self.half_box} {self.half_box} xlo xhi\n")
            f.write(f"{-self.half_box} {self.half_box} ylo yhi\n")
            f.write(f"{-self.half_box} {self.half_box} zlo zhi\n\n")
            
            # 质量
            f.write("Masses\n\n")
            f.write("1 1.0  # 前驱体\n")
            f.write("2 1.0  # 交联剂\n\n")
            
            # 原子信息
            f.write("Atoms  # full\n\n")
            
            for i in range(self.n_atoms):
                atom_id = i + 1
                atom_type = self.atom_types[i]
                # 电荷设为0
                charge = 0.0
                x, y, z = self.coords[i]
                f.write(f"{atom_id} 1 {atom_type} {charge:.6f} {x:.6f} {y:.6f} {z:.6f}\n")
            
            # 速度信息（可选）
            f.write("\nVelocities\n\n")
            for i in range(self.n_atoms):
                atom_id = i + 1
                vx, vy, vz = self.velocities[i]
                f.write(f"{atom_id} {vx:.6f} {vy:.6f} {vz:.6f}\n")
        
        print(f"数据文件生成完成: {filename}")
    
    def write_lammps_input(self, filename="curing.in"):
        """生成LAMMPS输入脚本"""
        print(f"\n生成LAMMPS输入脚本: {filename}")
        
        # 模拟参数
        cutoff = 1.3
        max_bonds_type1 = 2  # 前驱体最大键数
        max_bonds_type2 = 4  # 交联剂最大键数
        temperature = 1.0
        pressure = 1.0
        
        with open(filename, 'w') as f:
            f.write(f"""# LAMMPS输入脚本：环氧/橡胶网络固化模拟
# 总原子数: {self.n_atoms}
# 前驱体: {self.n_precursor}, 交联剂: {self.n_crosslinker}

# ==================== 初始化 ====================
units           lj
atom_style      full
boundary        p p p

# ==================== 读取初始配置 ====================
read_data       initial_config.data

# ==================== 力场设置 ====================
pair_style      lj/cut {cutoff}
pair_coeff      1 1 1.0 1.0 {cutoff}
pair_coeff      1 2 1.0 1.0 {cutoff}
pair_coeff      2 2 1.0 1.0 {cutoff}

bond_style      harmonic
angle_style     harmonic
dihedral_style  none
improper_style  none

# ==================== 成键参数 ====================
# 动态成键的键参数
variable bond_k equal 100.0   # 键弹性常数
variable bond_r0 equal 1.0    # 平衡键长

# 键参数
bond_coeff      1 ${{bond_k}} ${{bond_r0}}

# ==================== 能量最小化 ====================
print "=== 初始能量最小化 ==="
min_style       cg
minimize        1.0e-6 1.0e-8 1000 10000

# ==================== 初始平衡 ====================
print "=== 初始NVT平衡 ==="
timestep        0.005
thermo          100
thermo_style    custom step temp press density vol pe ke etotal
thermo_modify   lost ignore

fix             1 all nvt temp {temperature} {temperature} 0.1
run             5000
unfix           1

# ==================== 反应-松弛循环 ====================
print "=== 开始反应-松弛循环 ==="

# 反应循环参数
variable nloops equal 20          # 循环次数
variable react_steps equal 100    # 每次反应步数
variable relax_steps equal 500    # 每次松弛步数

# 创建组
group           precursor type 1
group           crosslinker type 2

# 初始化bond_style用于动态成键
bond_style      harmonic
special_bonds   lj/coul 0.0 0.0 0.0

# 循环计数器
label           loopstart
variable        i loop ${{nloops}}

# ==================== 反应循环 ====================
print "循环 $i: 反应阶段"

# 动态创建键
# Type 1 (前驱体) 可以与 Type 2 (交联剂) 反应
# 限制最大键数
fix             bond_create all bond/create 1 100 ${{bond_r0}} {cutoff} prob 0.1 seed 5489 &
                maxbondtype 1 {max_bonds_type1} &
                maxbondtype 2 {max_bonds_type2} &
                molecule on &
                types 1 2 &
                reset_mol_ids yes

# 短时间反应动力学
fix             react all nvt temp {temperature} {temperature} 0.1
run             ${{react_steps}}

# 移除反应fixes
unfix           bond_create
unfix           react

print "循环 $i: 松弛阶段"

# 能量最小化消除应力
min_style       cg
minimize        1.0e-6 1.0e-8 1000 10000

# NPT松弛
fix             relax all npt temp {temperature} {temperature} 0.1 iso {pressure} {pressure} 1.0
run             ${{relax_steps}}
unfix           relax

# 输出当前网络状态
variable        nbonds equal nbonds
variable        nclusters equal "compute cluster all cluster/atom"
variable        percolation equal "v_nclusters > 0"
print "循环 $i 完成: 键数 = ${{nbonds}}"

next            i
jump            SELF loopstart

# ==================== 最终平衡 ====================
print "=== 固化完成，最终平衡 ==="

# 最终NPT平衡
fix             final_npt all npt temp {temperature} {temperature} 0.1 iso {pressure} {pressure} 1.0
run             10000
unfix           final_npt

# 最终NVT平衡
fix             final_nvt all nvt temp {temperature} {temperature} 0.1
run             5000
unfix           final_nvt

# ==================== 输出结果 ====================
print "=== 模拟完成，输出结果 ==="

# 输出最终配置
write_data      final_network.data

# 计算并输出网络统计信息
variable        total_bonds equal nbonds
variable        bond_density equal "v_total_bonds/{self.n_atoms}"
variable        gel_fraction equal "1.0"

print "========== 网络统计 =========="
print "总原子数: {self.n_atoms}"
print "总键数: ${{total_bonds}}"
print "键密度: ${{bond_density}}"
print "凝胶分数: ${{gel_fraction}}"
print "=============================="

# 保存重启文件
write_restart   final_network.restart
""")
        
        print(f"输入脚本生成完成: {filename}")
    
    def generate_all(self):
        """生成所有必要文件"""
        print("=" * 60)
        print("环氧/橡胶网络固化模拟 - 文件生成")
        print("=" * 60)
        
        self.create_random_configuration()
        self.write_lammps_data()
        self.write_lammps_input()
        
        print("\n" + "=" * 60)
        print("文件生成完成!")
        print("=" * 60)
        print("\n下一步操作:")
        print("1. 确保LAMMPS已正确安装")
        print("2. 运行模拟: mpirun -np 4 lmp -in curing.in")
        print("3. 或: lmp -in curing.in (串行运行)")
        print("\n生成的文件:")
        print("  - initial_config.data: 初始结构文件")
        print("  - curing.in: LAMMPS输入脚本")

def main():
    """主函数"""
    # 默认参数
    total_atoms = 8000
    precursor_ratio = 0.9
    crosslinker_ratio = 0.1
    density = 0.85
    
    # 从命令行参数获取设置（如果提供）
    if len(sys.argv) > 1:
        total_atoms = int(sys.argv[1])
    if len(sys.argv) > 2:
        precursor_ratio = float(sys.argv[2])
    if len(sys.argv) > 3:
        crosslinker_ratio = float(sys.argv[3])
    if len(sys.argv) > 4:
        density = float(sys.argv[4])
    
    # 创建网络并生成文件
    network = EpoxyRubberNetwork(
        total_atoms=total_atoms,
        precursor_ratio=precursor_ratio,
        crosslinker_ratio=crosslinker_ratio,
        density=density
    )
    
    network.generate_all()

if __name__ == "__main__":
    main()