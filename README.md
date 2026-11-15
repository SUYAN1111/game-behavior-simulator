# Game Behavior Simulator

A reusable, configuration-driven player behavior simulation engine.

## 项目介绍

本项目用于生成可复现、可验证的游戏玩家行为模拟数据。

首个业务场景为网易《星绘友晴天》T01—T05 新手阶段。

项目将玩家画像、个人稳定特征、动态决策模型、可玩时间和游戏业务状态结合起来，模拟玩家的实际行为过程，并生成完整的原始事件日志。

## 核心目标

- 支持不少于 10,000 名模拟角色。
- 使用四类玩家画像及六项独立抽样的稳定特征。
- 使用正式确定的 Beta、Logistic、Softmax 和 D01—D05 动态决策规则。
- 支持 T01—T05 游戏状态机。
- 模拟正常推进、中途退出、多会话和跨日继续。
- 输出合法、可复现的原始事件 CSV 和 JSONL。
- 保存角色初始化数据、批次配置、随机种子及版本身份。
- 提供命令行生成、验证和数据质量诊断功能。
- 保持通用引擎与具体游戏业务配置分离。

## 项目边界

本仓库负责：

1. 玩家画像与行为模拟。
2. 原始事件生成。
3. 批次配置与数据导出。
4. 生成结果验证。

后续独立的分析项目负责：

- 重建业务事实表。
- 计算角色行为特征与正式指标。
- 留存、同期群及漏斗分析。
- 成员查询、证据下钻。
- 任务调度及离线 HTML 展示。

## 规范文档

- [Codex 工程行为规范](AGENTS.md)
- [首次开发任务](CODEX_START.md)
- [正式规范阅读索引](docs/REFERENCE_INDEX.md)
- [源文件清单与 SHA-256](docs/SOURCE_MANIFEST.md)

正式业务规则与数据契约均位于 `docs/source/`。

这些参考文件来自项目已确认版本，未经批准不得自行修改。

## 当前开发阶段

**阶段 1：模拟器与原始事件生成。**

Python 模拟引擎、文件导出、独立重读验证器和测试已实现。验收记录见 [开发验收报告](docs/09-01_开发验收报告.md)。

本阶段验收目标是通过终端真实生成并校验至少 10,000 名角色的完整原始行为日志。

## 使用方式

在仓库根目录使用 Windows PowerShell。运行环境需要 Python 3.10 以上和 NumPy 1.24 以上、3.0 以下。NumPy 用于正式 PCG64、Beta、正态和三角抽样，其余运行能力使用 Python 标准库。

本机已用 Python 3.14.3、NumPy 2.4.2 验证以下环境安装方式，虚拟环境复用本机已有 NumPy。

```powershell
Set-Location D:\game-behavior-simulator
python -m venv --system-site-packages .venv
.\.venv\Scripts\python.exe -m pip install -e . --no-deps --no-build-isolation --no-cache-dir
```

在已具备 NumPy 的环境中可以直接运行模块。每次生成使用新批次 ID。

```powershell
python -m game_behavior_simulator generate --roles 10000 --seed 101 --cohort-start 2026-11-02 --batch-id my_baseline_001
python -m game_behavior_simulator validate --batch-id my_baseline_001 --formal
python -m unittest discover -s tests -v
```

`--output` 可指定输出根目录，默认 `outputs/`。少于 10,000 角色会明确标记为开发批次。10,000 及以上的批次自动执行正式规模、特征均值及八项行为覆盖检查，`--formal` 可以对已有批次显式要求正式验收。

### 输出与重试

每批输出包含 `raw_events.csv`、`events.jsonl`、`role_profiles.csv`、`role_profiles.jsonl`、14 字段 `manifest.json`、`scenario_configs/`、`party_slots.json`、`party_instance_registry.json`、`activity_registry.json`、`input_summary.json`、`integrity.json` 和 `generation_report.json`。

原始 CSV 的列顺序为 `ts, account, role_id, role_name, event_name, event_id, session_id, event_seq, ingested_at, details`。`details` 为 JSON object。画像 JSONL 保留正式 14 字段。

写入先进入 `outputs/.<batch-id>.staging/`，完整重读验证通过后原子发布为 `outputs/<batch-id>/`。已有批次和同名暂存目录均受到保护。写入失败或中断会保留暂存数据及 `failure.json`，修复原因后使用新批次 ID 重新生成。

`validate` 会重新读取所有数据，核对字节摘要、四类基础输入的规范化摘要、事件集合摘要、两种格式的语义一致性、角色身份、时间预算、会话及五阶段业务证据。诊断包含按画像的事件数、任务开始与完成数、各回访自然日角色数、行为覆盖和路径分布。

规范化方法由 `manifest.code_version` 定位至 `config.canonical`，采用字段名排序、ASCII 转义、紧凑分隔符和有限 JSON 数值。角色按顺序编号、派对按日程顺序保留记录，业务数组保持原顺序。事件摘要按实际写出顺序，对每条规范化记录追加一个换行后计算 SHA-256。`input_summary.json` 保存四类基础输入摘要、组合摘要及事件摘要，`integrity.json` 保存实际文件字节摘要。

### 源码职责

| 文件 | 职责 |
|---|---|
| `__main__.py` | CLI 参数与命令编排 |
| `config.py` | 16 份来源哈希与 382 条正式配置校验 |
| `probability.py` | SHA-256/PCG64、最大余数、Logistic、Softmax |
| `profiles.py` | 14 字段画像、Beta 特征和个人日历 |
| `simulation.py` | D01—D05、会话调度及场景动作执行 |
| `rules.py` | 权威状态转移、动作资格及事件重放校验 |
| `activities.py` | 已启用的自主钓鱼活动注册 |
| `storage.py` | 成对导出、完整性摘要及安全批次发布 |
| `validation.py` | 独立磁盘重读及质量诊断 |

以上模块均位于 `game_behavior_simulator/`。`scenario_configs/` 保存十个正式 JSON 模块。`tools/extract_baseline.py` 从只读正式契约第 3.2 节恢复这些模块。运行时拒绝缺项、未知路径、类型变化及未授权的基线覆盖。

### 当前执行约定

事件采用零接收延迟，`ingested_at=ts`。观察范围覆盖七个首登同期群及最后同期群的完整 D7。事件会持续生成到统一观察截止，诊断累计量按该范围统计。时间窗口及事件接收截止均使用左闭右开语义。

失败恢复采用保留失败批次、以新 ID 完整重跑的方式。模型沿用正式基线系数。可选逐决策追踪功能尚未提供。

## 数据与版本管理

正式配置、源代码、测试和必要文档由 Git 管理。

大型模拟批次和运行中产生的文件默认保存在本地 `outputs/`，不提交至 Git。

原始行为数据遵守正式十字段事件 Schema，保持批次隔离、版本追踪和可复现性。

## 开发状态

- 正式数据契约：V1.0，已发布。
- 工程代码原则：V1.0，已确认。
- 模拟器代码已实现，自动化测试及真实批次结果见开发验收报告。
- 指标分析和 HTML：后续阶段。
