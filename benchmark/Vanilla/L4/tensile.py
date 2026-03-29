# generate_polymer.py
import numpy as np

num_chains = 100
beads_per_chain = 50
total_atoms = num_chains * beads_per_chain

# 创建盒子
box_size = 30.0

with open('polymer_melt.data', 'w') as f:
    f.write(f"# Polymer melt data file: {num_chains} chains of {beads_per_chain} beads each\n\n")
    f.write(f"{total_atoms} atoms\n")
    f.write(f"{num_chains * (beads_per_chain-1)} bonds\n")
    f.write("0 angles\n0 dihedrals\n0 impropers\n\n")
    f.write("3 atom types\n1 bond types\n0 angle types\n")
    f.write("0 dihedral types\n0 improper types\n\n")
    f.write(f"{-box_size/2} {box_size/2} xlo xhi\n")
    f.write(f"{-box_size/2} {box_size/2} ylo yhi\n")
    f.write(f"{-box_size/2} {box_size/2} zlo zhi\n\n")
    
    f.write("Masses\n\n")
    f.write("1 1.0\n2 1.0\n3 1.0\n\n")
    
    f.write("Atoms\n\n")
    atom_id = 1
    bond_id = 1
    
    for chain_id in range(1, num_chains + 1):
        # 随机起始点
        start_pos = np.random.uniform(-box_size/3, box_size/3, 3)
        
        for bead in range(beads_per_chain):
            # 添加小随机偏移
            if bead == 0:
                pos = start_pos
            else:
                # 沿着链方向随机移动
                pos = prev_pos + np.random.uniform(-0.8, 0.8, 3)
            
            atom_type = 1
            if chain_id <= num_chains//3:
                atom_type = 1
            elif chain_id <= 2*num_chains//3:
                atom_type = 2
            else:
                atom_type = 3
            
            f.write(f"{atom_id} {chain_id} {atom_type} 0.0  {pos[0]:.6f}  {pos[1]:.6f}  {pos[2]:.6f}\n")
            prev_pos = pos
            atom_id += 1
    
    f.write("\nBonds\n\n")
    atom_id = 1
    for chain in range(num_chains):
        for bead in range(beads_per_chain - 1):
            f.write(f"{bond_id} 1 {atom_id} {atom_id+1}\n")
            bond_id += 1
            atom_id += 1
        atom_id += 1  # 移动到下一链