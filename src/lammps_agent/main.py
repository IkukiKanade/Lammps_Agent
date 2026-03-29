import sys
from src.lammps_agent import config
from src.lammps_agent.core.agents import create_lammps_expert, create_user_proxy

def main():
    print(f"AutoGen Agent (Engineering Split Version) 已启动。")
    print(f"工作目录: {config.WORK_DIR}")
    print(f"知识库目录: {config.RAG_DIR}")
    print("="*50)
    
    assistant = create_lammps_expert()
    user_proxy = create_user_proxy()
    
    task = input("请输入您的 LAMMPS 模拟任务: ")
    
    # 开始对话
    user_proxy.initiate_chat(
        assistant,
        message=user_proxy.message_generator,
        problem=task
    )

if __name__ == "__main__":
    main()
