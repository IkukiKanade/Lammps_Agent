# 基于AutoGen的Lammps建模Agent—— Demo说明

## 一、 任务目标、定位与价值

本任务旨在构建一个 **基于大语言模型（LLM）的分子动力学（MD）模拟自动化 Agent** 的 MVP (Minimum Viable Product) 实现。在给定用户自然语言描述的化学/物理体系需求下，能够自动化地进行模型构建、参数配置，并生成可直接运行的 LAMMPS 输入文件与数据文件。

该 Agent 定位于 **计算材料科学领域的智能科研助理**，其核心价值在于验证：**在不依赖深厚编程与脚本经验的前提下，是否可以通过 Agentic Workflow 与领域专家知识（Expert Prompt）的协同，实现分子模拟全流程的“自然语言编程”，从而大幅降低科研门槛，提高建模效率与准确性。**

## 二、 已完成的核心能力

当前 Demo 已完成端到端的“需求-建模-代码生成”闭环，主要能力包括：

### 1. 自然语言需求理解与转化能力

Agent 能够从用户的非结构化自然语言描述（如“建立一个含有50条聚乙烯链的无定形盒子，密度0.85”）中识别关键物理参数（粒子数、分子类型、密度、盒子尺寸），并将其转化为结构化的模拟参数。

### 2. 复杂体系自动化建模能力 (Tool-Augmented)

不同于简单的文本生成，本 Agent 能够根据体系的复杂度，智能选择最优的建模策略（Strategy Selection）：

- **简单体系 (Simple Systems)**：对于气体、稀溶液或单一组分的均聚物熔体，Agent 优先使用 **Python 原生生成**。通过 `random.uniform` 或 `Random Walk` 算法快速生成坐标，减少外部依赖，效率极高。
- **复杂/高密度体系 (Complex Systems)**：对于高密度混合溶液、多组分共混体系，Agent 会自动识别并调用 **Packmol** 等外部物理工具。通过 `lammps_tools.py` 驱动 `packmol.exe` 进行几何优化与无重叠填充，有效解决了传统随机生成在高密度下的“原子重叠爆炸”问题。
- **文件格式标准化**：无论使用何种策略，最终均自动归一化生成符合 LAMMPS 格式规范的 `data` 文件（包含 Masses, Atoms, Bonds 等 section），确保下游计算的一致性。

### 3. 领域知识增强生成 (RAG)

集成了基于 **ChromaDB** 的检索增强生成（RAG）模块。当用户涉及到生僻的 LAMMPS 命令或特定的力场参数设置时，Agent 能够从本地索引的 LAMMPS 官方文档/知识库中检索相关上下文，减少幻觉，确保生成的输入脚本（Input Script）语法正确。

### 4. 多智能体协作与自我修正

采用 **AutoGen** 框架，构建了“LAMMPS 专家（Assistant）”与“用户执行器（UserProxy）”的双 Agent 架构。

- **专家 Agent**：负责逻辑推理、代码编写与错误分析。
- **执行 Agent**：负责代码执行、工具调用与反馈报错信息。
  两者通过多轮对话，能够自动捕捉执行过程中的错误（如 Packmol 报错、Python 语法错误）并进行自我修正。

## 三、 使用指南与示例 (User Guide & Demo)

### 1. 启动方式 (How to Run)

在项目根目录下，确保已安装依赖 (`pip install -r requirements.txt`)，并在.env文件中填入自己的API Key（测试开发过程中使用Deepseek-V3.2 Chat）然后运行启动脚本：

```bash
python run_agent.py
```

程序启动后，将进入交互式对话界面，等待用户输入模拟需求。

### 2. 输入示例 (Input Example)

- **用户当前问题 (必填)**：

  > **LAMMPS Agent 提示词**
  >
  > **一、体系总体要求**
  >
  > * **体系类型**: 粗粒化（CG）聚合物体系，嵌段型热塑性弹性体（TPE）
  > * **链结构**: 单条链总 bead 数 160，四嵌段均匀分布 `[ A-block ] – [ B-block ] – [ A-block ] – [ B-block ]` (A=硬段, B=软段)。
  > * **嵌段比例**: A:B = 2:8。A-block=16 beads, B-block=64 beads。
  > * **体系规模**: 总 bead 数 24000 (150 条链)。
  >
  > **二、非键相互作用（Nonbonded）**
  >
  > * **势函数**: LJ 势 (`pair_style lj/cut`)。
  > * **LJ 参数**: $\sigma=1.0$, $\epsilon_{AA}=5.0$, $\epsilon_{BB}=1.0$, $\epsilon_{AB}=2.236$ (Lorentz–Berthelot), $r_{cut}=2.5\sigma$。
  >
  > **三、键相互作用（Bonds）**
  >
  > * **键模型**: Harmonic bond (`bond_style harmonic`)。
  > * **参数**: $r_0=1.0\sigma$, $k_{bond}=100 \epsilon/\sigma^2$。
  >
  > **四、角相互作用（Angles）**
  >
  > * **角势类型**: Harmonic angle (`angle_style harmonic`)。
  > * **规则**: 软段 (B-B-B) 无角势；硬段 (A-A-A) $\theta_0=180^\circ, K_\theta=8\epsilon$；混合角无角势。
  >
  > **五、输出与建模要求**
  >
  > * 生成 LAMMPS data 文件 (atoms/bonds/angles) 和 input 脚本。
  > * Type 1: A, Type 2: B。
  > * 初始构型：随机放置，避免重叠。
  >
  > **六、模拟流程与设置**
  >
  > * **Minimization**: `minimize 1.0e-4 1.0e-6 1000 10000`
  > * **Equilibration**: NVT (Langevin), T=1.0, step=0.005, run 10000.
  > * **Output**: Thermo every 100, Dump `dump.tpe_cg.lammpstrj` every 1000.
  >

### 3. 输出说明 (Output Explanation)

每次任务执行后，将在工作目录（Lammps）生成以下核心产物：

1. **结构化数据文件 (`tpe_cg.data`)**：
   - 包含 **24000** 个粗粒化粒子 (Beads) 的坐标、拓扑结构。
   - 精确构建了 **150** 条四嵌段共聚物链 (`A16-B64-A16-B64`)。
   - 包含完整的 Bonds (Harmonic) 和 Angles 信息。
2. **LAMMPS 输入脚本 (`tpe_cg.in`)**：
   - 包含 `pair_coeff` (LJ), `bond_coeff` (Harmonic), `angle_coeff` (Harmonic) 等力场参数设置。
   - 实现了 `minimize` (能量最小化) 和 `fix nvt` (Langevin 热浴) 的标准平衡流程。
3. **执行日志与中间文件**：
   - 生成过程中的 Python 脚本或 Packmol 输入文件。

### 4. Data 文件生成协议 (Protocol Steps)

以下是 Agent 在生成 LAMMPS Data 文件时遵循的核心协议（摘自 `lammps_expert.md`）：

**Phase 1: 策略选择 (Strategy Selection)**

在生成 Data 文件前，Agent 必须根据体系复杂度选择合适的生成策略。

| 场景                             | 推荐策略                  | 适用工具                                      |
| :------------------------------- | :------------------------ | :-------------------------------------------- |
| 简单/低密度体系 (如气体、稀溶液) | 直接 Python 生成          | `random.uniform`, `lammps_tools.py`       |
| 均聚物熔体 (Homopolymer Melt)    | 随机行走 + PBC处理        | Python (Random Walk)                          |
| 复杂拓扑 (如嵌段、梳型、环状)    | 分层构建法 (Hierarchical) | Python (自定义类/函数)                        |
| 高密度/多组分混合 (High Density) | 外部填充工具              | `Packmol` (优先), `Moltemplate`           |
| 晶体结构 (Crystal)               | 晶格命令 (Lattice)        | LAMMPS 内置 `create_atoms` (不需 Data 文件) |

**Phase 2: 数据结构规范 (Data Structure Specification)**

Agent 生成的 Python 脚本必须严格遵守以下 LAMMPS Data 文件格式要求。

1. **头部定义 (Header)**:
   * 必须包含 `atoms` 数量。
   * 必须明确声明 `atom types`, `bond types` 等数量。
   * 必须定义盒子尺寸 `xlo xhi`, `ylo yhi`, `zlo zhi`。
2. **质量定义 (Masses)**:
   * 必须为所有声明的 `atom types` 定义质量。
3. **原子坐标 (Atoms)**:
   * **Atom Style**: 必须与 Input 脚本中的 `atom_style` 一致（如 `molecular` 或 `full`）。
4. **拓扑连接 (Bonds/Angles)**:
   * 确保 `Atom-ID` 存在，不要引用不存在的原子。

**Phase 3: 构型生成算法 (Configuration Algorithms)**

1. **随机行走 (Random Walk)**: 用于生成单条高分子链，步长固定为键长，方向随机。
2. **边界处理 (Boundary Handling)**:
   * **周期性**: 使用 Unwrapped 坐标，**严禁**手动折叠坐标。
   * **非周期性**: 使用拒绝采样。
3. **复杂拓扑构建**: 针对嵌段共聚物或接枝聚合物的分层构建逻辑。

**Phase 4: Packmol 集成协议 (Packmol Integration)**

当需要生成高密度混合体系时，Agent 优先编写 Packmol 输入文件：

1. 生成单分子模板 (`.xyz` 或 `.pdb`)。
2. 编写 Packmol 脚本 (`pack.inp`) 进行填充。
3. 将生成的 `system_packed.xyz` 转换回 Data 格式，重建拓扑。

**Phase 5: 输出自检 (Self-Correction)**

* 检查 Header 与 Body 的一致性（如 `N atoms` 与行数是否匹配）。
* 检查质量完整性和盒子合理性。

## 四、 核心原理 (工程架构与 Prompt 设计)

本项目基于 **AutoGen** 框架开发，通过工程化手段弥补通用大模型在垂直领域的不足。

### 1. 基于 Expert Prompt 的领域知识注入

在 `src/lammps_agent/prompts/lammps_expert.md` 中构建了 **300+ 行** 的系统提示词（System Prompt）。

- **角色设定**：强制模型扮演资深计算材料科学家。
- **思维链（CoT）约束**：强制模型在写代码前进行“体系分析 -> 工具选择 -> 参数确认”的思考过程。
- **负面约束**：明确禁止模型生成不存在的 LAMMPS 命令，以及 **禁止 Agent 执行长时间的 MD 模拟（`run` 命令仅用于测试或被严格限制），仅专注于输入文件的准备**。

### 2. 工具解耦与功能调用 (Function Calling)

将复杂的几何建模逻辑从 LLM 推理中剥离，封装为 Python 工具类 (`src/lammps_agent/tools/lammps_tools.py`)。

- **PackmolRunner**：封装了 Packmol 的标准输入输出流，使得 LLM 只需编写简单的 `.inp` 模板即可驱动复杂的 Fortran 程序。
- **Fail-Fast 机制**：在 `main.py` 中实现了环境自检，确保关键依赖（如 API Key, `packmol.exe`）就绪。

### 3. 动态配置与环境隔离

- **配置中心 (`config.py`)**：通过 `.env` 管理敏感信息（API Keys），实现代码与配置分离。
- **动态 Prompt**：支持在运行时动态加载和替换 System Prompt 中的变量（如工作目录路径），增强了 Agent 的环境适应性。

### 4. RAG 知识库构建

使用 **all-MiniLM-L6-v2** 模型对 LAMMPS 官方手册进行 Embedding 向量化，并使用 ChromaDB 存储。当 Agent 遇到不确定的命令格式时，通过语义检索获取最新的命令语法，辅助代码生成。

## 五、 当前 Baseline 的能力边界

需要明确的是，本次完成的是 LAMMPS Agent 的 **MVP / Baseline** 版本，其能力边界包括：

### 1. 侧重“前处理”而非“计算”

Agent 的核心能力在于 **生成（Generation）** 而非 **执行（Execution）**。

- **能做**：生成高质量的 `.data` 和 `.in` 文件，完成建模和参数设置。
- **不能做**：直接调用 LAMMPS 引擎运行大规模并行计算（这通常需要 HPC 环境）。Agent 仅负责“准备好一切”。

### 2. 建模能力的局限性

- 对于 **高分子、混合溶液** 等可以通过 Packmol 解决的体系表现良好。
- 对于 **复杂的晶体构建（如异质结、位错）** 或 **需要特定力场参数文件（如 ReaxFF 的 ffield 文件）** 的场景，目前依赖用户提供基础文件或仅能生成模板。

### 3. 当前主要待优化点

- **力场匹配精度**：目前主要依赖通用力场（OPLS-AA, CHARMM 等）的简化参数，对于特殊原子的参数自动分配可能不够精确。
- **交互体验**：目前主要通过 CLI (Command Line Interface) 交互，目前未添加可视化图形界面。
- **生成成功率**：针对复杂体系的data文件生成，具有一定的失败率。
- **in文件生成优化**：目前该Agent主要针对于data文件的建模进行了优化，对in文件的优化可能不足，输出的in文件可能会存在语法错误

## 六、 Baseline 的价值与验证结论

从当前 Demo 的运行结果来看，该 Baseline 已验证以下关键结论：

- **通过工程化手段可实现“科研级”的精准控制**：
  单纯的大模型在处理精确物理参数时容易出错，但通过 **LLM + Rule-based Tools (Packmol)** 的协同设计，可以确保粒子数、密度、几何结构等关键参数的准确。
- **专家知识（Expert Prompt）可逼近人类专家水平**：
  在限定的分子建模场景内，通过 300+ 行的 Expert Prompt 注入领域知识，Agent 展现出了接近初级计算材料科学研究员的逻辑推理能力（如根据密度选择建模工具、根据体系选择系综）。
- **显式反馈降低了模拟失败率**：
  通过 AutoGen 的多轮对话与自修正机制，Agent 能够在提交任务给 LAMMPS 之前，在“草稿阶段”就拦截掉大量的语法错误和逻辑漏洞（如原子重叠、丢失参数），显著降低了下游计算资源的浪费。

该 Baseline 证明了“科学建模”这一复杂能力可以从通用的科研工作中拆解出来，形成独立、可复用的智能系统组件。

## 七、 性能评估与问题分析

### 1. 当前效果 (Benchmark 示例)

为了量化评估 Agent 的性能，我们构建了一套包含 **5 个难度等级 (L1-L5)** 的标准测试集，涵盖了从简单高分子熔体到复杂反应性交联网络的各类典型场景。我们对比了 **本 Agent** 与 **DeepSeek-V3 (Web 版)** 在相同 Prompt 下的表现。

> **Benchmark 数据集查阅**:
> 所有测试案例的原始输入、生成文件及日志均已存放于 `benchmark/` 目录下：
>
> - **Agent 生成结果**: `benchmark/Agent/`
> - **Vanilla LLM (DeepSeek) 生成结果**: `benchmark/Vanilla/`
> - **文件路径**: `c:\Users\Ikuki_Kanade\Desktop\LAMMPS_Agent_Portfolio\benchmark`

**评分标准 (总分 100 分)**：

- **文件完整性 (10分)**: 生成了必要的 `.in` 和 `.data` 文件。
- **数据结构正确性 (30分)**: `.data` 文件的 Header、Masses、Atoms、Bonds 部分完整且格式正确 (如 `atom_style` 列数匹配)。
- **物理逻辑完备性 (60分)**:
  - 力场定义 (`pair_style`, `bond_style`) 正确。
  - **关键物理参数**: 是否正确设置 `special_bonds` (高分子模拟的关键)。
  - 模拟流程: 是否包含 Minimization 和 Equilibration (NVT/NPT)。

**Benchmark 结果概览**:

| 难度         | 测试案例 (Case ID)        | 任务描述                                               | Vanilla LLM (DeepSeek Web) | LAMMPS Agent (Ours)             |
| :----------- | :------------------------ | :----------------------------------------------------- | :------------------------- | :------------------------------ |
| **L1** | **Polymer Melt**    | 生成 100 条链长 50 的聚合物熔体，密度 0.85，NVT 平衡。 | **80**               | **100**                   |
| **L2** | **Block Copolymer** | 双嵌段共聚物 (A20-B20) 微相分离，需正确分配原子类型。  | 85                         | 100                             |
| **L3** | **Annealing**       | 聚合物退火过程 (300K -> 600K -> 300K)，需多阶段控制。  | 60 (Atom Style Mismatch)   | 60 (Data Format Error)          |
| **L4** | **Deformation**     | 单轴拉伸实验，需计算应力-应变曲线 (Stress-Strain)。    | 60 (Syntax Error + Style)  | **70** (Dependency Error) |
| **L5** | **Crosslinking**    | 环氧树脂固化 (反应性 MD)，需动态拓扑更新。             | 50 (Missing Bond Types)    | **70** (Minor Syntax)     |

> **注**: L1-L5 结果基于自动化打分脚本 (`tests/benchmark_scorer.py`) 并启用 **Runtime Check**。侧重评估代码的**逻辑完成度**与**可修复性**。
>
> - **L4 对比**: Agent 代码逻辑完备 (100分)，仅因缺失前序任务输出文件而无法运行 (-30分)，实际完成度极高。Vanilla LLM 则存在 Atom Style 不匹配 (-10分) 和 Input 语法错误 (-30分) 双重问题。
> - **L5 对比**: Agent 仅存在微小语法错误 (-30分)，核心逻辑与 Data 结构正确。Vanilla LLM 虽生成了 Input 脚本，但 Data 文件缺失 `bond types` 定义 (-20分)，导致反应性模拟在物理上无法实现，属于严重建模缺陷。

### 2. 问题分析 (Case Study)

- **模糊需求理解偏差**：主要集中在用户描述模棱两可的场景，例如“建立一个高分子体系”，未指定链长或单体类型。当前 Agent 会倾向于使用默认值（聚乙烯），需要进一步引入 **主动追问 (Active Questioning)** 机制。
- **极简指令处理受限**：当用户输入的指令过于简单（仅描述体系名称，完全缺失尺寸、数量、力场等关键参数）时，Agent 目前无法自动补全所有必要上下文，导致无法生成有效文件。这表明 Agent 在面对“零信息量”输入时的鲁棒性仍需提升。
- **力场参数匹配难点**：对于非标准残基或新型材料，Agent 目前难以自动生成准确的力场参数文件（如 .prm），这仍是目前分子模拟自动化的瓶颈。

## 八、 下一步可演进方向 (Roadmap)

在 Baseline 之上，后续可以逐步引入：

- **更细粒度的意图与多任务组合解析**：
  支持“建模+计算+分析”的全流程意图。例如：“建立模型 -> NPT 平衡 -> 升温熔化 -> 计算扩散系数”。
- **基于历史行为的意图先验建模**：
  记忆用户的常用力场、常用模拟步长偏好，减少重复输入。
- **多 Agent 协作下的复杂学术任务拆解能力**：
  引入“文献阅读 Agent”与“数据分析 Agent”，实现从文献复现到结果绘图的全自动化。
- **基于模型分析效果的评估**：
  建立标准的 MD Benchmark 数据集，量化评估 Agent 在不同体系（金属、生物、高分子）下的建模能力。
