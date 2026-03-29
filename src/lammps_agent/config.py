import os
import sys
import io
import logging
from pathlib import Path
from dotenv import load_dotenv

# 1. 基础环境配置 (Match autogen_agent.py)
# 强制设置标准输出为 utf-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 设置 Hugging Face 镜像
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

# 配置日志
logging.basicConfig(level=logging.INFO)

# 2. 路径定义
# 假设 config.py 在 src/lammps_agent/config.py
CURRENT_FILE = Path(__file__).resolve()
PACKAGE_ROOT = CURRENT_FILE.parent  # src/lammps_agent
PROJECT_ROOT = PACKAGE_ROOT.parent.parent  # LAMMPS_Agent_Portfolio

# 工作目录 (Match autogen_agent.py: script_dir/Lammps)
# 这里 script_dir 对应 PROJECT_ROOT (因为 autogen_agent.py 在根目录)
WORK_DIR = PROJECT_ROOT / "Lammps"
if not WORK_DIR.exists():
    WORK_DIR.mkdir(exist_ok=True)

# RAG 目录 (Match autogen_agent.py: script_dir/chroma_db)
RAG_DIR = PROJECT_ROOT / "chroma_db"
if not RAG_DIR.exists():
    RAG_DIR.mkdir(exist_ok=True)

# Prompt 目录
PROMPT_DIR = PACKAGE_ROOT / "prompts"

# 3. .env 加载 (Match autogen_agent.py logic)
dotenv_path = PROJECT_ROOT / ".env"
if dotenv_path.exists():
    load_dotenv(dotenv_path)
    print(f"已加载配置文件: {dotenv_path}")
else:
    load_dotenv()
    print("尝试默认加载 .env")

# 4. LLM 配置
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api.deepseek.com")

config_list = [
    {
        "model": "deepseek-chat",
        "api_key": OPENAI_API_KEY,
        "base_url": OPENAI_BASE_URL,
    }
]

LLM_CONFIG = {
    "config_list": config_list,
    "temperature": 0.1,
}

def load_prompt(filename="lammps_expert.md", **kwargs):
    """
    加载 Markdown 格式的 System Prompt，并支持动态变量替换。
    :param filename: prompts 目录下的文件名
    :param kwargs: 需要替换的变量，如 work_dir
    :return: 格式化后的 Prompt 字符串
    """
    prompt_path = PROMPT_DIR / filename
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt file not found: {prompt_path}")
    
    with open(prompt_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    # 注入默认变量
    if "work_dir" not in kwargs:
        kwargs["work_dir"] = str(WORK_DIR).replace("\\", "\\\\")
        
    try:
        # 使用 Jinja2 风格的双大括号 {{ var }} 进行替换
        for key, value in kwargs.items():
            content = content.replace(f"{{{{ {key} }}}}", str(value))
            content = content.replace(f"{{{{{key}}}}}", str(value))
            
    except Exception as e:
        print(f"Error formatting prompt: {e}")
        
    return content
