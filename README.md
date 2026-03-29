# LAMMPS Agent

基于大语言模型（LLM）与 AutoGen 框架的分子动力学（MD）模拟自动化 Agent。

本项目定位于**计算材料科学领域的智能科研助理**。通过自然语言交互，Agent 能够自动理解化学/物理体系需求，智能调用外部工具（如 Packmol），并生成可直接运行的 LAMMPS 数据文件（`.data`）与输入脚本（`.in`）。

## 核心特性

- **自然语言建模**：将非结构化的自然语言描述（如“建立含有50条聚乙烯链的无定形盒子，密度0.85”）自动转化为精确的分子模拟参数。
- **智能策略与工具调用 (Tool-Augmented)**：
  - **简单体系**：原生 Python 算法（随机行走等）快速生成。
  - **复杂/高密度体系**：自动调用外部物理工具（如 Packmol）进行几何优化，解决“原子重叠爆炸”问题。
- **双 Agent 协作架构**：基于 AutoGen 构建“LAMMPS 专家”与“用户执行器”双智能体，支持代码自动执行与错误自修复（Self-Correction）。
- **RAG 知识增强**：集成 ChromaDB，从本地 LAMMPS 官方文档中检索命令语法，减少大模型幻觉，确保脚本准确性。

## 项目结构

```text
LAMMPS_Agent_Portfolio/
├── src/
│   └── lammps_agent/
│       ├── core/          # AutoGen 核心逻辑与 Agent 定义
│       ├── tools/         # 外部工具封装 (如 Packmol 调用)
│       ├── prompts/       # 领域专家 System Prompt (lammps_expert.md)
│       └── main.py        # Agent 启动与配置入口
├── docs/                  # 项目文档与介绍
├── benchmark/             # L1-L5 难度测试集与 Vanilla LLM 对比结果
├── tests/                 # 测试与自动化评分脚本
├── run_agent.py           # 交互式 CLI 启动脚本
├── .env.example           # 环境变量配置模板
└── requirements.txt       # Python 依赖清单
```

## 快速开始

### 1. 环境准备

建议使用 Python 3.10+ 环境。

```bash
# 克隆仓库
git clone https://github.com/IkukiKanade/Lammps_Agent.git
cd Lammps_Agent

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置 API Key

本项目默认配置使用 DeepSeek API（兼容 OpenAI 接口格式）。

1. 复制环境模板文件：
   ```bash
   cp .env.example .env
   ```
2. 打开 `.env` 文件，填入你的 API Key：
   ```env
   OPENAI_API_KEY=your_api_key_here
   OPENAI_BASE_URL=https://api.deepseek.com
   ```

### 3. 运行 Agent

在根目录下执行启动脚本，进入交互式对话界面：

```bash
python run_agent.py
```

**输入示例**：
> "建立一个含有100条聚乙烯链的熔体体系，每条链50个单体，目标密度0.85，使用 OPLS-AA 力场进行 NVT 平衡，输出 lammps data 文件和 in 脚本。"

Agent 将在 `Lammps/` 目录下自动生成相应的 `.data` 和 `.in` 文件。

## Benchmark 评估

我们构建了 5 个难度等级 (L1-L5) 的标准测试集。结果表明，通过工程化与 Expert Prompt 的结合，本 Agent 在数据结构正确性与物理逻辑完备性上显著优于 Vanilla LLM（纯大语言模型生成）。

详细评测与对比结果请参考：[Agent_Benchmark](docs/Agent_Benchmark.md)

## 待优化与未来方向

- 提升极简模糊指令下的自动补全与主动追问（Active Questioning）能力。
- 增强复杂拓扑（如交联网络、复杂晶体）的生成成功率。
- 引入“多任务解析”，实现“建模 -> 计算 -> 分析”的全流程自动化。

## License

本项目仅供学习与面试展示使用。
