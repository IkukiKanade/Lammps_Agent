import sys
import subprocess
import os

def main():
    """
    Wrapper script to run the LAMMPS Agent using the standard python -m module approach.
    This ensures that imports work correctly regardless of how the script is invoked.
    """
    # 获取当前脚本所在目录 (项目根目录)
    project_root = os.path.dirname(os.path.abspath(__file__))
    
    # 构造命令: python -m src.lammps_agent.main
    # 使用 sys.executable 确保使用当前活动的 Python解释器
    cmd = [sys.executable, "-m", "src.lammps_agent.main"]
    
    # 传递所有命令行参数
    cmd.extend(sys.argv[1:])
    
    print(f"Starting LAMMPS Agent from: {project_root}")
    print(f"Command: {' '.join(cmd)}")
    print("-" * 50)
    
    try:
        # 在项目根目录下运行
        subprocess.run(cmd, cwd=project_root, check=True)
    except KeyboardInterrupt:
        # 捕获 Ctrl+C，避免打印丑陋的 Traceback
        print("\n\n[Run Agent] 程序已由用户终止。")
    except subprocess.CalledProcessError as e:
        print(f"\n[Run Agent] 程序异常退出，退出码: {e.returncode}")
        sys.exit(e.returncode)

if __name__ == "__main__":
    main()
