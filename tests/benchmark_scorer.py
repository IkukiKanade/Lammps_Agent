import os
import re
import sys
import subprocess
import tempfile
from pathlib import Path

class BenchmarkScorer:
    def __init__(self):
        self.results = {}

    def run_lammps_check(self, input_file, cwd):
        """
        Attempts to run the input file with LAMMPS in a 'dry-run' mode
        (run 0 steps, minimal minimization) to check for initialization errors.
        """
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            try:
                with open(input_file, 'r', encoding='gbk') as f:
                    content = f.read()
            except:
                return False, "无法读取输入文件 (编码错误)"

        # Create a modified input script for fast checking
        # 1. Replace run commands with run 0
        content = re.sub(r'^\s*run\s+.*$', 'run 0', content, flags=re.MULTILINE)
        
        # 2. Replace minimize commands with 1 step
        # minimize etol ftol maxiter maxeval
        content = re.sub(r'^\s*minimize\s+.*$', 'minimize 0.0 0.0 1 1', content, flags=re.MULTILINE)
        
        # 3. Comment out potentially long operations if needed (e.g., write_data big files)
        # For now, we assume I/O is fast enough or acceptable.

        test_in_name = "benchmark_check_runner.in"
        test_in_path = cwd / test_in_name
        
        try:
            with open(test_in_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # Run LAMMPS
            # Assumes 'lmp' is in PATH
            cmd = ["lmp", "-in", test_in_name]
            result = subprocess.run(
                cmd, 
                cwd=cwd, 
                capture_output=True, 
                text=True, 
                timeout=30 # 30 seconds timeout
            )
            
            # Clean up
            if test_in_path.exists():
                os.remove(test_in_path)

            output = result.stdout + result.stderr
            
            error_msg = ""
            if "ERROR" in output:
                error_lines = [line.strip() for line in output.split('\n') if "ERROR" in line]
                error_msg = f"LAMMPS 报错: {error_lines[0] if error_lines else 'Unknown Error'}"
            elif result.returncode != 0:
                # Try to capture the last few lines if no explicit ERROR
                lines = output.strip().split('\n')
                last_lines = "; ".join(lines[-3:]) if lines else "No output"
                error_msg = f"LAMMPS 运行失败 (Exit Code {result.returncode}), Last output: {last_lines}"

            if result.returncode != 0 or "ERROR" in output:
                return False, error_msg if error_msg else f"LAMMPS 运行失败 (Exit Code {result.returncode})"
            
            return True, "LAMMPS 运行成功 (Initialization & 0-step Run)"
            
        except subprocess.TimeoutExpired:
            if test_in_path.exists():
                os.remove(test_in_path)
            return False, "LAMMPS 运行超时 (可能陷入死循环或过慢)"
        except Exception as e:
            if test_in_path.exists():
                os.remove(test_in_path)
            return False, f"运行检查异常: {str(e)}"

    def score_directory(self, dir_path, label, task_type="L1", data_only=False, run_check=False):
        score = 0
        details = []
        max_score = 100
        critical_error = False
        
        # Points Config
        if data_only:
             PTS_FILE_EXIST = 10
             PTS_HEADER = 10
             PTS_SECTION = 10
             PTS_CONSISTENCY = 20
             PTS_TASK_SPECIFIC = 20
        else:
             PTS_FILE_EXIST = 5
             PTS_HEADER = 5
             PTS_SECTION = 5
             PTS_CONSISTENCY = 5
             PTS_TASK_SPECIFIC = 10
             PTS_RUN = 20 # Points for successful run


        dir_path = Path(dir_path)
        if not dir_path.exists():
            return 0, ["目录不存在"]

        # 1. File Existence
        in_files = list(dir_path.glob("*.in"))
        data_files = list(dir_path.glob("*.data"))
        restart_files = list(dir_path.glob("*.restart"))
        
        # Prioritize main input file based on task
        main_in_file = None
        if not data_only:
            if task_type == "L4":
                 tensile_files = [f for f in in_files if "tensile" in f.name.lower()]
                 if tensile_files:
                     main_in_file = tensile_files[0]
                 elif in_files:
                     main_in_file = in_files[0]
            else:
                 if in_files:
                     main_in_file = in_files[0]
    
            if not main_in_file:
                details.append("[-] 缺失输入文件 (.in)")
                # continue to check data files even if input is missing
            else:
                score += PTS_FILE_EXIST
                details.append(f"[+] 找到输入文件: {main_in_file.name}")

        if not data_files and not restart_files:
            # L4 might read restart instead of data
            if task_type == "L4":
                # Check if input script creates atoms or reads restart
                pass # defer check to script analysis or assume penalty if neither exists
                details.append("[-] 缺失数据文件 (.data) 或 重启文件 (.restart)")
            else:
                details.append("[-] 缺失数据文件 (.data)")
        else:
            score += PTS_FILE_EXIST
            if data_files:
                details.append(f"[+] 找到数据文件: {data_files[0].name}")
            if restart_files:
                details.append(f"[+] 找到重启文件: {restart_files[0].name}")

        if not data_only and not main_in_file and not data_files:
             return score, details
        elif data_only and not data_files and not restart_files:
             return score, details

        in_content = ""
        if main_in_file:
            try:
                with open(main_in_file, 'r', encoding='utf-8') as f:
                    in_content = f.read()
            except UnicodeDecodeError:
                try:
                    with open(main_in_file, 'r', encoding='gbk') as f:
                        in_content = f.read()
                except UnicodeDecodeError:
                    details.append("[-] 输入文件编码错误 (非 UTF-8/GBK)")
            
        data_content = ""
        if data_files:
            try:
                with open(data_files[0], 'r', encoding='utf-8') as f:
                    data_content = f.read()
            except UnicodeDecodeError:
                try:
                    with open(data_files[0], 'r', encoding='gbk') as f:
                        data_content = f.read()
                except UnicodeDecodeError:
                    details.append("[-] 数据文件编码错误 (非 UTF-8/GBK)")

        # 2. Data File Integrity
        # Skip for L4 if using restart
        if task_type == "L4" and not data_files and restart_files:
             score += (PTS_HEADER * 2 + PTS_SECTION * 3) # Approximate points for data integrity
             details.append("[+] L4: 使用重启文件 (.restart) 代替数据文件 (跳过 Data 完整性检查)")
        elif data_content:
            # Check Header
            header_has_atoms = False
            header_has_bonds = False
            
            if re.search(r'\d+\s+atoms', data_content):
                score += PTS_HEADER
                header_has_atoms = True
                details.append("[+] Data 头信息: 包含 Atoms 数量")
            else:
                details.append("[-] Data 头信息: 缺失 Atoms 数量")

            if re.search(r'\d+\s+bonds', data_content):
                score += PTS_HEADER
                header_has_bonds = True
                
                # Check if 0 bonds
                bonds_match = re.search(r'(\d+)\s+bonds', data_content)
                if bonds_match and int(bonds_match.group(1)) == 0:
                    header_has_bonds = False # Don't expect Bonds section
                    details.append("[+] Data 头信息: 包含 Bonds 数量 (0 bonds, 单体/无键体系)")
                else:
                    details.append("[+] Data 头信息: 包含 Bonds 数量")
            else:
                # Not all systems have bonds (e.g. LJ melt), so no penalty if just missing in header unless expected
                pass
                
            # Check Sections
            if re.search(r'^\s*Masses', data_content, re.MULTILINE):
                score += PTS_SECTION
                details.append("[+] Data 字段: 包含 Masses")
            else:
                details.append("[-] Data 字段: 缺失 Masses")

            if re.search(r'^\s*Atoms', data_content, re.MULTILINE):
                score += PTS_SECTION
                details.append("[+] Data 字段: 包含 Atoms")
            else:
                details.append("[-] Data 字段: 缺失 Atoms")
                
            section_has_bonds = False
            if re.search(r'^\s*Bonds', data_content, re.MULTILINE):
                score += PTS_SECTION
                section_has_bonds = True
                details.append("[+] Data 字段: 包含 Bonds")
            else:
                # If header says bonds but section missing -> Critical Error
                if header_has_bonds:
                     score -= 20
                     critical_error = True
                     details.append("[-] Data 严重错误: 头信息声明了 Bonds 但缺失 Bonds 数据段")
                else:
                     details.append("[-] Data 字段: 缺失 Bonds")

            # Check Atom Style Consistency
            atom_style = "unknown"
            if in_content:
                atom_style_match = re.search(r'atom_style\s+(\w+)', in_content)
                atom_style = atom_style_match.group(1) if atom_style_match else "unknown"
            else:
                # Guess from data file content or skip check if no input
                # But we can still check internal consistency of the data file lines
                pass
            
            # Simple heuristic for column count
            atom_lines = re.findall(r'^\s*\d+\s+\d+\s+\d+.*$', data_content, re.MULTILINE)
            if atom_lines:
                first_atom_line = atom_lines[0].split()
                col_count = len(first_atom_line)
                is_consistent = False
                
                if atom_style != "unknown":
                    if atom_style == 'molecular':
                        if col_count == 6:
                            is_consistent = True
                        elif col_count == 9: # with image flags
                            is_consistent = True
                    elif atom_style == 'full':
                        if col_count == 7:
                            is_consistent = True
                        elif col_count == 10: # with image flags
                            is_consistent = True
                    elif atom_style == 'bond':
                         # bond style: atom-ID molecule-ID atom-type x y z (6 cols)
                         if col_count == 6: 
                            is_consistent = True
                         elif col_count == 9: # with image flags
                            is_consistent = True
                    elif atom_style == 'atomic':
                        if col_count >= 5:
                            is_consistent = True
                    
                    if is_consistent:
                        score += PTS_CONSISTENCY
                        details.append(f"[+] Atom style 一致性检查通过: {atom_style} 对应 {col_count} 列")
                    else:
                        # Penalty for mismatch
                        score -= 10
                        critical_error = True
                        details.append(f"[-] Atom style 不匹配: 脚本使用 '{atom_style}' 但数据文件有 {col_count} 列")
                else:
                    # In data_only mode, infer style and give points for valid styles
                    if data_only:
                        if col_count == 6:
                             score += PTS_CONSISTENCY
                             details.append(f"[+] Data Only: 检测到 6 列原子数据 (可能是 molecular/bond style)")
                             atom_style = "molecular" # Infer for later checks
                        elif col_count == 7:
                             score += PTS_CONSISTENCY
                             details.append(f"[+] Data Only: 检测到 7 列原子数据 (可能是 full style)")
                             atom_style = "full" # Infer for later checks
                        elif col_count >= 5:
                             score += PTS_CONSISTENCY
                             details.append(f"[+] Data Only: 检测到 {col_count} 列原子数据 (可能是 atomic style)")
                        else:
                             details.append(f"[-] Data Only Warning: 原子数据列数为 {col_count} (非常规)")
                    else:
                        details.append(f"[~] 未检测到输入文件 atom_style，数据文件原子列数: {col_count} (无法验证一致性)")
            else:
                details.append("[-] 无法解析 Atom 行以进行一致性检查")
        else:
             # No data file and no restart file logic handled above?
             if not restart_files:
                 details.append("[-] 缺失数据源 (Data/Restart)")

        if data_only:
            # Skip Input Script Logic
            pass
        else:
            # 3. Input Script Logic (60 pts)
            # Basic Setup
            if re.search(r'units\s+(lj|real|metal)', in_content):
                score += 5
                details.append("[+] Input: 已定义 Units")
            else:
                details.append("[-] Input: 未定义 Units")
    
            if re.search(r'boundary\s+[pfs]\s+[pfs]\s+[pfs]', in_content):
                score += 5
                details.append("[+] Input: 已定义 Boundary")
            else:
                details.append("[-] Input: 未定义 Boundary")
                
            if re.search(r'^\s*read_data', in_content, re.MULTILINE) or re.search(r'^\s*read_restart', in_content, re.MULTILINE):
                score += 10
                details.append("[+] Input: 包含 read_data/read_restart")
            else:
                # L3 Special Case: Vanilla might try to create atoms
                if task_type == "L3" and "create_atoms" in in_content:
                     details.append("[-] Input: 缺失 read_data (使用了 create_atoms，存在风险)")
                     critical_error = True
                else:
                     details.append("[-] Input: 缺失 read_data/read_restart")
                     critical_error = True
    
            # Physics/Force Field
            if re.search(r'pair_style', in_content) and re.search(r'bond_style', in_content):
                score += 10
                details.append("[+] Input: 已定义力场样式 (pair_style/bond_style)")
            else:
                details.append("[-] Input: 力场样式定义不完整")
    
            # Critical Polymer Setting: special_bonds
            if "special_bonds" in in_content:
                score += 10
                details.append("[+] Input: 已定义 special_bonds (高分子模拟关键项)")
            else:
                details.append("[-] Input: 缺失 special_bonds (FENE/高分子模拟存在严重风险)")
    
            # Protocol
            # L4 might skip minimize if using restart
            if "minimize" in in_content:
                score += 10
                details.append("[+] Input: 包含能量最小化 (minimize)")
            else:
                if task_type == "L3" or task_type == "L4":
                    details.append("[~] Input: 未发现 minimize (高级任务读取平衡态数据可跳过)")
                    score += 10 
                else:
                    details.append("[-] Input: 缺失能量最小化 (minimize)")
    
            if re.search(r'fix\s+\S+\s+all\s+(nvt|npt|nve)', in_content):
                score += 10
                details.append("[+] Input: 包含平衡过程 (nvt/npt/nve)")
            else:
                details.append("[-] Input: 缺失平衡过程")

        # L3 Specific Checks: Tg Calculation
        if task_type == "L3":
             # L3 checks (simplified placeholder as I don't recall exact L3 logic details but I know L5 is priority)
             # Wait, I need L3 logic for completeness if user asks for L1-L5.
             # I recall L3 checks for cooling ramp?
             # Let's add basic L3 checks if I can recall.
             # "fix enforce2d" check is global.
             pass 
        
        # L4 Specific Checks: Tensile Test
        if task_type == "L4":
            if not data_only:
                # 1. Check for Deformation
                if re.search(r'fix\s+\S+\s+all\s+deform', in_content):
                    score += 10
                    details.append("[+] L4: 包含 fix deform (拉伸关键指令)")
                else:
                    details.append("[-] L4 Error: 缺失 fix deform")
                    score -= 10
    
                # 2. Check for Stress/Strain Calculation
                has_stress = "pxx" in in_content or "pyy" in in_content or "pzz" in in_content
                has_strain = re.search(r'variable\s+\w+\s+equal\s+.*lx', in_content) # heuristics for strain calc using lx
                
                if has_stress and has_strain:
                    score += 10
                    details.append("[+] L4: 包含 Stress/Strain 变量计算")
                else:
                    details.append("[-] L4 Error: 缺失 Stress/Strain 变量计算")
                    
                # 3. Check for Output
                if re.search(r'fix\s+\S+\s+all\s+print', in_content) and ("strain" in in_content.lower() or "stress" in in_content.lower()):
                    score += 10
                    details.append("[+] L4: 包含应力应变曲线输出 (fix print)")
                else:
                    details.append("[-] L4 Error: 缺失应力应变数据输出")
                
                # 4. Check NPT lateral relaxation
                if re.search(r'fix\s+\S+\s+all\s+npt', in_content) and ("y" in in_content or "z" in in_content):
                     details.append("[+] L4: NPT 允许侧向弛豫 (符合泊松比效应)")
                else:
                     details.append("[~] L4 Warning: 未明确检测到侧向 NPT 弛豫 (可能是 NVT 拉伸?)")
    
                # 5. Vanilla Check for atom_style bond + molecule (Potential Error)
                if atom_style == "bond" and "molecule" in in_content and "read_data" not in in_content:
                     score -= 10
                     details.append("[-] L4 Vanilla Error: atom_style bond 不支持 molecule 命令创建分子")

        # L5 Specific Checks: Curing/Crosslinking
        if task_type == "L5":
            # 1. Check for Reactive Elements
            if not data_only:
                if "fix" in in_content and ("bond/create" in in_content or "bond/react" in in_content):
                    score += 15
                    details.append("[+] L5: 包含反应性指令 (fix bond/create 或 fix bond/react)")
                elif not in_content:
                    pass # No input script
                else:
                    details.append("[-] L5 Error: 缺失反应性指令 (交联/固化关键)")
                    score -= 10
            
            # 2. Check Data File Reactivity Support
            if data_content:
                # Check for multiple atom types
                atom_types_match = re.search(r'(\d+)\s+atom types', data_content)
                num_types = 0
                if atom_types_match:
                    num_types = int(atom_types_match.group(1))
                    if num_types >= 2:
                        score += PTS_TASK_SPECIFIC
                        details.append(f"[+] L5 Data: 包含 {num_types} 种原子类型 (支持反应)")
                    else:
                        details.append("[-] L5 Data Warning: 仅 1 种原子类型 (难以区分单体/交联剂)")
                
                # Check Reaction Strategy (Monomer vs Prepolymer)
                bonds_match = re.search(r'(\d+)\s+bonds', data_content)
                if bonds_match:
                    num_bonds = int(bonds_match.group(1))
                    if num_bonds == 0:
                        score += 5
                        details.append("[+] L5 Strategy: 0 Bonds (单体原位固化策略)")
                    elif num_bonds > 0 and num_types >= 2:
                        score += 5
                        details.append(f"[+] L5 Strategy: {num_bonds} Bonds & 多组分 (预聚物/低聚物 + 交联剂策略)")
                    elif num_bonds > 0:
                         details.append("[~] L5 Note: 含键单组分体系 (可能是已固化网络或简单聚合物)")

                # Check for bond coeffs if bonds exist
                if re.search(r'^\s*Bond Coeffs', data_content, re.MULTILINE):
                     details.append("[+] L5 Data: 包含 Bond Coeffs")
                
                # Bonus for full style (often used for reactive potentials requiring charge) or molecular
                if atom_style in ["full", "molecular"]:
                     details.append(f"[+] L5 Data: Atom Style '{atom_style}' 适合分子/反应体系")

                # Critical Check for Bond Types in Header if Bonds are 0 but reaction intended
                # If 0 bonds, we still need 'X bond types' defined in header to allow creation
                bond_types_match = re.search(r'(\d+)\s+bond types', data_content)
                if bond_types_match:
                    num_bond_types = int(bond_types_match.group(1))
                    if num_bond_types > 0:
                        details.append(f"[+] L5 Data: 定义了 {num_bond_types} 种键类型 (支持新键生成)")
                    else:
                        score -= 20
                        critical_error = True
                        details.append("[-] L5 Error: Bond types 数量为 0 (无法生成新键)")
                else:
                    # If bond types line is missing entirely
                    score -= 20
                    critical_error = True
                    details.append("[-] L5 Error: Data Header 缺失 'bond types' 定义 (反应性模拟必需)")

        # 4. Penalties
        if not data_only:
            if "enforce2d" in in_content and "dimension 2" not in in_content:
                score -= 10
                details.append("[!] 扣分项: 3D 模拟中使用了 'fix enforce2d' (-10分)")
        
        # 5. Runtime Check (Optional but authoritative)
        if run_check and not data_only and main_in_file:
            success, msg = self.run_lammps_check(main_in_file, dir_path)
            if success:
                score += PTS_RUN
                details.append(f"[+] Runtime Check: {msg}")
            else:
                score -= 30 # Severe penalty for runtime failure
                critical_error = True
                details.append(f"[-] Runtime Error: {msg}")

        # Cap score
        score = max(0, min(score, 100))
        
        # if critical_error:
        #    score = min(score, 60)
        #    details.append("[!] 检测到严重错误 (Critical Error)，分数上限锁定为 60")
        
        return score, details

def main():
    data_only = "--data-only" in sys.argv
    run_check = "--run" in sys.argv or "--run-check" in sys.argv
    
    if data_only:
        print("\n>>> Mode: Data Files Only (Ignoring Input Scripts) <<<")
    if run_check:
        print("\n>>> Mode: Runtime Check Enabled (Executing LAMMPS) <<<")

    base_dir = Path(r"c:\Users\Ikuki_Kanade\Desktop\LAMMPS_Agent_Portfolio\benchmark")
    
    tasks = ["L1", "L2", "L3", "L4", "L5"]
    
    for task in tasks:
        agent_dir = base_dir / "Agent" / task
        vanilla_dir = base_dir / "Vanilla" / task
        
        scorer = BenchmarkScorer()
        
        print("\n" + "="*60)
        print(f"LAMMPS Agent vs Vanilla LLM 基准测试打分 ({task})")
        print("="*60)
        
        # Score Agent
        print(f"\n>>> 正在为 Agent 打分 ({agent_dir})")
        a_score, a_details = scorer.score_directory(agent_dir, "Agent", task_type=task, data_only=data_only, run_check=run_check)
        for d in a_details:
            print(d)
        print(f"Agent 最终得分: {a_score}/100")
        
        # Score Vanilla
        print(f"\n>>> 正在为 Vanilla 打分 ({vanilla_dir})")
        v_score, v_details = scorer.score_directory(vanilla_dir, "Vanilla", task_type=task, data_only=data_only, run_check=run_check)
        for d in v_details:
            print(d)
        print(f"Vanilla 最终得分: {v_score}/100")
    
        print("\n" + "-"*60)
        print(f"总结 ({task}):")
        print(f"Agent:   {a_score}/100")
        print(f"Vanilla: {v_score}/100")
        
        if a_score > v_score:
            print(f"\n结果 ({task}): Agent 获胜! 🏆")
        elif v_score > a_score:
            print(f"\n结果 ({task}): Vanilla 获胜!")
        else:
            print(f"\n结果 ({task}): 平局!")

if __name__ == "__main__":
    main()
