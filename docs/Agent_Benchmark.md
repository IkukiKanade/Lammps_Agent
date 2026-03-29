# LAMMPS Agent Benchmark Suite

本文档包含 5 个 Benchmark 任务，用于评估 LAMMPS AI Agent 的能力。任务从基础的体系平衡到复杂的反应性分子动力学（Reactive MD），旨在测试 Agent 生成有效的 `.data` 文件和 `.in` 脚本的能力。

这些 Prompt 经过标准化设计，既适用于自动化 Agent，也适用于直接输入到 DeepSeek 网页版进行对照测试。

---

## 🟢 Level 1: Entry (均聚物熔体平衡)
**Core Competency:** 基础珠子-弹簧模型（Bead-Spring Model）的生成与松弛。

**Prompt:**
```markdown
### 📋 LAMMPS Task: Homopolymer Melt Equilibration (Level 1) **任务目标 (Objective):** 创建并平衡一个简单的粗粒化高分子熔体（Polymer Melt）体系。 **体系设定 (System Specifications):** 1. **模型 (Model):** 标准的 Kremer-Grest 珠子-弹簧模型。 2. **组成 (Composition):** 一个盒子包含 100 条线性高分子链。 3. **链长 (Chain Length):** 每条链 50 个 beads（Type 1 原子）。 4. **力场 (Force Field):** * **Bonds:** FENE potential ($K=30.0, R_0=1.5, \epsilon=1.0, \sigma=1.0$)。 * **Pairwise:** Lennard-Jones (LJ) potential ($\epsilon=1.0, \sigma=1.0, r_c=2.5$)。 5. **规模 (Scale):** 总原子数 5,000。目标数密度 $\rho = 0.85$。 **交付物 (Deliverables):** 1. **Data 文件** (`melt.data`): 包含正确的 Atoms, Bonds, Masses 等部分。 初始构型应尽量减少重叠（例如使用 Packmol 或 Random Walk 算法生成）。 2. **Input 脚本** (`equil.in`): 读取 `melt.data`。 执行能量最小化 (`minimize`) 以消除初始重叠。 运行 NVT 动力学（Langevin thermostat, $T=1.0$）进行 10,000 steps 以松弛链构型。 每 100 steps 输出一次热力学数据（step, temp, press, pe）。
```

---

## 🔵 Level 2: Intermediate (嵌段共聚物微相分离)
**Core Competency:** 多原子类型（Multi-type）体系处理与相互作用参数（Interaction Parameters）调优。

**Prompt:**
```markdown
### 📋 LAMMPS Task: Block Copolymer Microphase Separation (Level 2) **任务目标 (Objective):** 模拟双嵌段共聚物（Diblock Copolymer）的自组装（Self-assembly）行为，生成微相分离结构。 **体系设定 (System Specifications):** 1. **高分子 (Polymer):** 对称 A-B 双嵌段共聚物（Type 1 - Type 2）。 2. **链结构 (Chain Architecture):** 总链长 $N=40$（20 个 A beads + 20 个 B beads）。 3. **数量 (Count):** 200 条链（总共 8,000 原子）。 4. **力场 (Force Field - Flory-Huggins $\chi$ 参数模拟):** * **Bonds:** FENE (标准参数)。 * **Pairwise:** LJ units。 * 同种相互作用 ($\epsilon_{11}, \epsilon_{22}$): 1.0 (吸引, Attractive)。 * 异种相互作用 ($\epsilon_{12}$): 设为 1.0 但 `cutoff` $r_c = 1.12$ (纯排斥 WCA potential) 或者设 $\epsilon_{12}=0.5$ (弱吸引)。 * 目的: 让 A 和 B 互相排斥以驱动相分离（Phase Separation）。 **交付物 (Deliverables):** 1. **Data 文件** (`bcp.data`): 在每个分子内正确分配原子类型（1 代表 Block A，2 代表 Block B）。 2. **Input 脚本** (`phase_sep.in`): 读取 `bcp.data`。 可选：使用 Soft potential 进行预推斥（Push-off）以防止初始重叠导致的崩溃。 运行足够长的 NPT 或 NVT（例如 50,000 steps）以允许扩散和 Domain formation。 输出 `dump` 文件 (`*.lammpstrj`) 以便可视化观察相分离结构。
```

---

## 🟡 Level 3: Advanced (玻璃化转变温度 Tg 测定)
**Core Competency:** 非平衡 MD（Non-equilibrium MD），变量控制与数据分析。

**Prompt:**
```markdown
### 📋 LAMMPS Task: Glass Transition Temperature Calculation (Level 3) **任务目标 (Objective):** 通过降温（Cooling Ramp）模拟，测定高分子的玻璃化转变温度 ($T_g$)。 **体系设定 (System Specifications):** 1. **模型 (Model):** 标准的 Kremer-Grest 珠子-弹簧模型。 2. **组成 (Composition):** 100 条线性高分子链，每条链 50 个 beads（总原子数 5,000）。 3. **力场 (Force Field):** * **Bonds:** FENE potential ($K=30.0, R_0=1.5, \epsilon=1.0, \sigma=1.0$)。 * **Pairwise:** Lennard-Jones (LJ) potential ($\epsilon=1.0, \sigma=1.0, r_c=2.5$)。 4. **初始状态:** 密度 $\rho \approx 0.85$ 的平衡熔体。 **模拟流程 (Input Script `tg_calc.in`):** 1. **初始化与平衡:** 创建体系或读取 Data 文件。 在高温 ($T=1.0$) 下平衡 5,000 steps。 2. **降温 (Cooling Ramp):** 使用 `fix npt` 将体系从 $T_{start}=1.0$ 线性冷却至 $T_{stop}=0.1$。 压力: $P=0.0$ (或 1.0)。 时长: 至少运行 50,000 steps (慢速冷却很关键)。 3. **数据记录 (Data Recording):** 使用 `fix print` 或 `thermo` log 将 Temperature 和 Density (或 Volume) 输出到特定文本文件 (`cooling_curve.txt`)。 频率: 每 100 或 500 steps 记录一次。 **目标:** 最终的数据应显示出 Volume-Temperature 曲线中的“拐点”（Kink），该点即代表 $T_g$。
```

---

## 🟠 Level 4: Expert (单轴拉伸与力学性能)
**Core Competency:** 变形控制（fix deform）与应力张量（Stress Tensor）计算。

**Prompt:**
```markdown
### 📋 LAMMPS Task: Uniaxial Tensile Test (Level 4) **任务目标 (Objective):** 执行单轴拉伸变形测试，计算应力-应变曲线（Stress-Strain Curve）。 **体系设定 (System Specifications):** 1. **模型 (Model):** 标准的 Kremer-Grest 珠子-弹簧模型。 2. **组成 (Composition):** 100 条线性高分子链，每条链 50 个 beads（总原子数 5,000）。 3. **力场 (Force Field):** * **Bonds:** FENE potential ($K=30.0, R_0=1.5, \epsilon=1.0, \sigma=1.0$)。 * **Pairwise:** Lennard-Jones (LJ) potential ($\epsilon=1.0, \sigma=1.0, r_c=2.5$)。 4. **初始状态 (Initial State):** 处于 $T=0.1$ (玻璃态) 和 $P=0.0$ 下的平衡体系。 注: 脚本应包含生成初始玻璃态的过程（熔体 -> 降温 -> 平衡）。 **模拟流程 (Input Script `tensile.in`):** 1. **变形 (Deformation):** 使用 `fix deform` 沿 x 方向拉伸盒子。 应变速率 (Strain rate): 工程应变速率约 $0.001 / \tau$。 侧向边界 (y, z): 使用 `fix npt` (anisotropic) 保持 $P=0$，允许泊松收缩（Poisson contraction）。 2. **应力计算 (Stress Calculation):** 计算应力张量分量（特别是 $P_{xx}$）。 注意: LAMMPS 的 Pressure 是负的应力 ($P_{xx} = -\sigma_{xx}$)。 3. **输出 (Output):** 定义变量 `Strain`（基于盒子长度变化或时间）。 定义变量 `Stress` ($-P_{xx}$)。 将 Strain vs. Stress 数据保存到 `stress_strain.txt`。 运行直到 Strain = 1.0 (100% 伸长率) 或发生断裂。
```

---

## 🔴 Level 5: Master (动态交联网络/橡胶固化)
**Core Competency:** 反应性 MD（Reactive MD），动态拓扑改变，复杂的 Loop 逻辑。

**Prompt:**
```markdown
### 📋 LAMMPS Task: Reactive Curing of Epoxy/Rubber Network (Level 5) **任务目标 (Objective):** 使用动态成键（Dynamic Bond Creation）模拟热固性网络的固化过程（Curing Process）。 **体系设定 (System Specifications):** 1. **原子数:** 总共约 5,000 - 10,000 原子。 2. **组分:** * **前驱体 (Precursor, 90%):** 线性链（Type 1）。 * **交联剂 (Crosslinker, 10%):** 小分子多官能度试剂（Type 2）。 3. **反应:** Type 1 原子可以与 Type 2 原子成键。 **模拟流程 (Input Script `curing.in`):** 1. **初始化:** 创建含有 Precursor 和 Crosslinker 的混合熔体。 2. **反应-松弛循环 (Reaction-Relaxation Loop) [关键]:** 严禁 连续运行 `fix bond/create`。 必须实现一个 loop（例如 20 个循环）： React: 开启 `fix bond/create` 一小段时间（允许生成新键）。 Relax: 执行 `minimize`，随后进行短时间的 `fix npt/nvt` 动力学，以消除新键带来的应力。 3. **参数:** 设置成键截断半径 (`cutoff`) 约为 $1.3 \sigma$。 限制每个原子的最大键数（例如 Type 2 最多形成 3 或 4 个键）。 4. **目标:** 生成一个统一的三维网络（Infinite Cluster）。 避免 "Bond atoms missing" 错误（需要稳健的松弛逻辑）。
```
