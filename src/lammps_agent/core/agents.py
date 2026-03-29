import os
import autogen
from autogen.agentchat.contrib.retrieve_user_proxy_agent import RetrieveUserProxyAgent
from src.lammps_agent import config

def create_lammps_expert():
    """
    创建并返回 LAMMPS 专家 Agent。
    """
    system_message = config.load_prompt("lammps_expert.md")
    
    agent = autogen.AssistantAgent(
        name="LAMMPS_Expert",
        llm_config=config.LLM_CONFIG,
        system_message=system_message,
    )
    return agent

def create_user_proxy():
    """
    创建 User Proxy Agent，负责执行代码和 RAG 检索。
    """
    # RAG 配置逻辑 (Match autogen_agent.py)
    rag_dir = config.RAG_DIR
    chroma_db_path = rag_dir
    rag_docs_path = rag_dir

    # 检查数据库是否存在
    if chroma_db_path.exists() and any(chroma_db_path.iterdir()):
        print(f"检测到已有向量数据库 ({chroma_db_path})，跳过文档重建过程。")
        print("注意：如果您添加了新文档，请删除 chroma_db 文件夹以触发重建。")
        rag_docs_path = None
    else:
        print(f"未检测到向量数据库，正在扫描 {rag_dir} 中的知识文档...")
        allowed_extensions = ['.txt', '.md', '.pdf']
        rag_files = []
        if rag_dir.exists():
            for root, dirs, files in os.walk(rag_dir):
                for file in files:
                    if any(file.lower().endswith(ext) for ext in allowed_extensions):
                        rag_files.append(os.path.join(root, file))
        
        if not rag_files:
            print(f"警告: 在 {rag_dir} 中未找到支持的文档 ({allowed_extensions})。RAG 将无法提供额外知识。")
            rag_docs_path = None
        else:
            print(f"找到 {len(rag_files)} 个有效文档 (已过滤掉无关数据文件)，开始建立索引...")
            rag_docs_path = rag_files

    # User Proxy
    user_proxy = RetrieveUserProxyAgent(
        name="User_Executor",
        human_input_mode="NEVER",
        max_consecutive_auto_reply=30,
        # ⚠️ 注意：此处恢复了 autogen_agent.py 的原始逻辑。
        # 原逻辑为严格匹配 "TERMINATE"，可能导致死循环。
        # 为了稳定性，我这里应用了之前的修复 (忽略大小写 + 包含匹配)
        is_termination_msg=lambda x: "TERMINATE" in x.get("content", "").upper(),
        retrieve_config={
            "task": "qa",
            "docs_path": rag_docs_path,
            "chunk_token_size": 2000,
            "model": config.LLM_CONFIG["config_list"][0]["model"],
            "client": autogen.UserProxyAgent,
            "embedding_model": "all-MiniLM-L6-v2",
            "get_or_create": True,
            "collection_name": "lammps_rag_collection",
            "db_config": {
                "path": str(config.RAG_DIR), # ChromaDB path
            },
            # ⚠️ 为了防止 RAG 死循环，这里保留 customized_prompt 的修复
             "customized_prompt": """You are a helpful assistant.
Below is context from the LAMMPS knowledge base:
{input_context}

User Question: {input_question}

Instructions:
1. If the context contains the answer, answer the question and end with "TERMINATE".
2. If the context is relevant but incomplete, reply "UPDATE CONTEXT".
3. If the context is irrelevant or you have tried updating multiple times, answer to the best of your ability or state you don't know, and end with "TERMINATE".
""",
        },
        code_execution_config={
            "work_dir": str(config.WORK_DIR),
            "use_docker": False,
        },
        system_message="""
        我负责：
        1. 根据你的需求，从 RAG 知识库中检索相关信息提供给你。
        2. 执行你给出的代码。
        如果代码执行成功，我会把输出告诉你。
        如果代码执行失败，我会把错误信息告诉你，请你根据错误修复代码。
        """
    )
    return user_proxy
