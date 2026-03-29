import numpy as np
import math
import random
from scipy.spatial import KDTree

def generate_polymer_melt(num_chains=100, chain_length=50, density=0.85, 
                          bond_length=0.97, sigma=1.0, seed=12345):
    """
    生成聚合物熔体的初始结构
    
    参数:
    num_chains: 链的数量
    chain_length: 每条链的长度 (beads数量)
    density: 目标密度
    bond_length: 平衡键长
    sigma: LJ直径
    seed: 随机种子
    """
    
    np.random.seed(seed)
    random.seed(seed)
    
    total_atoms = num_chains * chain_length
    
    # 计算模拟盒子尺寸
    volume = total_atoms / density
    box_length = volume ** (1.0/3.0)
    
    print(f"总原子数: {total_atoms}")
    print(f"目标密度: {density}")
    print(f"模拟盒尺寸: {box_length:.4f}")
    
    # 初始化原子坐标
    coordinates = []
    atom_types = []
    bonds = []
    
    atom_id = 1
    bond_id = 1
    
    # 为每条链生成随机起点
    chain_starts = []
    for _ in range(num_chains):
        start_pos = np.random.rand(3) * (box_length - 2*bond_length) + bond_length
        chain_starts.append(start_pos)
    
    # 使用KDTree检查重叠并调整位置
    print("生成链结构并检查重叠...")
    
    # 为每条链生成初始构象 (随机行走)
    for chain_idx in range(num_chains):
        # 链的起始位置
        if len(coordinates) > 0:
            # 使用KDTree找到最近邻距离
            tree = KDTree(coordinates)
            attempts = 0
            while attempts < 100:
                # 随机选择一个已放置的原子作为参考
                ref_idx = random.randint(0, len(coordinates)-1)
                ref_pos = coordinates[ref_idx]
                
                # 在参考原子周围随机位置开始新链
                angle = random.random() * 2 * math.pi
                phi = random.random() * math.pi
                r = bond_length * 2
                
                start_pos = ref_pos + np.array([
                    r * math.sin(phi) * math.cos(angle),
                    r * math.sin(phi) * math.sin(angle),
                    r * math.cos(phi)
                ])
                
                # 应用周期性边界条件
                start_pos = np.mod(start_pos, box_length)
                
                # 检查是否与其他原子太近
                if len(coordinates) > 0:
                    dists, _ = tree.query(start_pos.reshape(1, -1), k=3)
                    if dists[0][0] > 0.9 * sigma:
                        break
                
                attempts += 1
            
            if attempts == 100:
                # 如果找不到合适位置，随机放置
                start_pos = np.random.rand(3) * (box_length - 2*bond_length) + bond_length
        else:
            # 第一条链
            start_pos = np.array([box_length/4, box_length/4, box_length/4])
        
        # 生成链的随机行走
        current_pos = start_pos.copy()
        coordinates.append(current_pos.copy())
        atom_types.append(1)  # 所有原子类型为1
        prev_atom_id = atom_id
        atom_id += 1
        
        for bead_idx in range(1, chain_length):
            # 随机方向
            angle = random.random() * 2 * math.pi
            phi = random.random() * math.pi
            
            # 新位置
            new_pos = current_pos + np.array([
                bond_length * math.sin(phi) * math.cos(angle),
                bond_length * math.sin(phi) * math.sin(angle),
                bond_length * math.cos(phi)
            ])
            
            # 应用周期性边界条件
            new_pos = np.mod(new_pos, box_length)
            
            # 检查与所有原子的重叠
            overlap = False
            if len(coordinates) > 10:  # 当有足够原子时检查
                tree = KDTree(coordinates)
                dists, _ = tree.query(new_pos.reshape(1, -1), k=10)
                if dists[0][0] < 0.85 * sigma:  # 检查最近邻距离
                    overlap = True
            
            # 如果重叠，尝试调整位置
            attempts = 0
            while overlap and attempts < 20:
                angle = random.random() * 2 * math.pi
                phi = random.random() * math.pi
                
                new_pos = current_pos + np.array([
                    bond_length * math.sin(phi) * math.cos(angle),
                    bond_length * math.sin(phi) * math.sin(angle),
                    bond_length * math.cos(phi)
                ])
                new_pos = np.mod(new_pos, box_length)
                
                if len(coordinates) > 10:
                    tree = KDTree(coordinates)
                    dists, _ = tree.query(new_pos.reshape(1, -1), k=10)
                    if dists[0][0] >= 0.85 * sigma:
                        overlap = False
                
                attempts += 1
            
            coordinates.append(new_pos.copy())
            atom_types.append(1)
            
            # 添加键
            bonds.append((bond_id, 1, prev_atom_id, atom_id))
            bond_id += 1
            
            current_pos = new_pos.copy()
            prev_atom_id = atom_id
            atom_id += 1
        
        if (chain_idx + 1) % 10 == 0:
            print(f"已生成 {chain_idx + 1}/{num_chains} 条链")
    
    coordinates = np.array(coordinates)
    
    # 计算实际密度
    actual_density = total_atoms / (box_length ** 3)
    print(f"\n实际密度: {actual_density:.6f}")
    
    # 检查最近邻距离
    tree = KDTree(coordinates)
    distances, _ = tree.query(coordinates, k=2)
    avg_min_distance = np.mean(distances[:, 1])
    print(f"平均最近邻距离: {avg_min_distance:.6f}")
    
    return {
        'coordinates': coordinates,
        'atom_types': atom_types,
        'bonds': bonds,
        'box_length': box_length,
        'num_atoms': total_atoms,
        'num_bonds': len(bonds),
        'num_chains': num_chains,
        'chain_length': chain_length
    }

def write_lammps_data(data_dict, filename='polymer_melt.data'):
    """
    写入LAMMPS data文件
    """
    
    coords = data_dict['coordinates']
    atom_types = data_dict['atom_types']
    bonds = data_dict['bonds']
    box_length = data_dict['box_length']
    num_atoms = data_dict['num_atoms']
    num_bonds = data_dict['num_bonds']
    
    with open(filename, 'w') as f:
        # 文件头
        f.write(f"LAMMPS data file for polymer melt (Kremer-Grest model)\n\n")
        
        # 原子、键等数量
        f.write(f"{num_atoms} atoms\n")
        f.write(f"{num_bonds} bonds\n")
        f.write(f"0 angles\n")
        f.write(f"0 dihedrals\n")
        f.write(f"0 impropers\n\n")
        
        # 原子类型数
        f.write(f"1 atom types\n")
        f.write(f"1 bond types\n")
        f.write(f"0 angle types\n")
        f.write(f"0 dihedral types\n")
        f.write(f"0 improper types\n\n")
        
        # 盒子尺寸
        f.write(f"{-0.1*box_length:.6f} {1.1*box_length:.6f} xlo xhi\n")
        f.write(f"{-0.1*box_length:.6f} {1.1*box_length:.6f} ylo yhi\n")
        f.write(f"{-0.1*box_length:.6f} {1.1*box_length:.6f} zlo zhi\n\n")
        
        # 质量
        f.write("Masses\n\n")
        f.write("1 1.0\n\n")
        
        # 原子
        f.write("Atoms\n\n")
        for i in range(num_atoms):
            atom_id = i + 1
            mol_id = (i // data_dict['chain_length']) + 1
            atom_type = atom_types[i]
            x, y, z = coords[i]
            f.write(f"{atom_id} {mol_id} {atom_type} 0.0 {x:.6f} {y:.6f} {z:.6f}\n")
        
        # 键
        f.write("\nBonds\n\n")
        for bond in bonds:
            bond_id, bond_type, atom1, atom2 = bond
            f.write(f"{bond_id} {bond_type} {atom1} {atom2}\n")
    
    print(f"\nLAMMPS data文件已保存到: {filename}")
    print(f"盒子尺寸: {box_length:.4f} ({-0.1*box_length:.4f} to {1.1*box_length:.4f})")
    
    return filename

def main():
    """
    主函数：生成聚合物熔体并写入LAMMPS data文件
    """
    
    # 参数设置
    params = {
        'num_chains': 100,      # 链的数量
        'chain_length': 50,     # 每条链的长度
        'density': 0.85,        # 目标密度
        'bond_length': 0.97,    # 平衡键长（稍小于σ=1.0）
        'sigma': 1.0,           # LJ直径
        'seed': 12345           # 随机种子
    }
    
    print("="*60)
    print("聚合物熔体初始结构生成器")
    print("="*60)
    print(f"链数: {params['num_chains']}")
    print(f"链长: {params['chain_length']}")
    print(f"总原子数: {params['num_chains'] * params['chain_length']}")
    print(f"目标密度: {params['density']}")
    print("="*60)
    
    # 生成聚合物熔体
    data_dict = generate_polymer_melt(**params)
    
    # 写入LAMMPS data文件
    output_file = 'polymer_melt.data'
    write_lammps_data(data_dict, output_file)
    
    print("\n" + "="*60)
    print("生成完成！")
    print("下一步:")
    print(f"1. 使用生成的 {output_file} 作为LAMMPS输入")
    print("2. 在高温(T=1.0)下平衡体系")
    print("3. 进行降温模拟计算Tg")
    print("="*60)

if __name__ == "__main__":
    main()