# Codex数据仓库与指标实现规范 V1.0

## 正式出版信息

| 项目 | 内容 |
|---|---|
| 项目 | 网易《星绘友晴天》新手行为分析 |
| 文档版本与状态 | V1.0；用户授权正式出版 |
| 发布日期 | 2026-11-15（Asia/Shanghai） |
| 整合设计来源 | 三份已审核的V1.0-RC；来源SHA-256见正式交付清单 |
| 权威依据 | 执行映射中的14份现行规范，版本保持不变 |
| 实施边界 | 数据契约、指标计算和验证规则；不规定代码分层、模块名、Agent或Harness方案 |
| 运行验证状态 | SQL为MySQL 8参考方言，待运行验证；模拟器与BF/L4自动化验收未运行 |

本文件正式保留四层14对象、L3的113字段、role_features的75字段、metric_results的31字段、55项指标、382条配置叶路径及两张派对基础表各六字段。F1—F5、RC-S01、RC-P01与现行B-1/B-2/B-3规则完整保留。正式出版只调整发布状态、版本登记、目录导航和链接，不改变统计口径。

### 版本身份及登记边界

- **文档发布版本：**本次三份交付物均为V1.0，发布至03_交付成果。
- **业务规范版本：**14份上游规格仍采用执行映射所列版本；不把其版本统一替换成V1.0，不修改上游文件。
- **指标定义版本：**本次将55项已审核定义登记为metric_version=V1.0，逐项内容SHA-256见第13章。历史V0.2-review仅为原工作稿示例，不得用作本次正式生产定义的版本。
- **指标定义内容摘要：**Hdef仅对第13章对应规范化定义JSON计算；同一(metric_id,metric_version)只允许一个内容。定义变更必须另行确认并升版，不能覆盖同版本。
- **批次配置与派生版本：**batch_config_version、experiment_version、random_implementation_version、derivation_version和实际代码版本仍来自真实执行批次；文档出版不替它们编造编号。

第13章登记的是本次实际出版的规范文本与定义内容，不代表已产生任何模拟批次、指标结果、成员文件或生产运行记录。运行时须按第7章路径规则提取相同定义并核验Hdef，按第9.6节完成可信校验后才能计算和发布结果。

### 阅读导航

1. 第1—2章：项目目标、14对象及关联。
2. 第3—5章：L1/L2字典、配置验证、L3六张事实表。
3. 第6—7章：75个角色特征字段、31个指标结果字段及成员契约。
4. 第8—9章：55项指标、统一时间边界、快照和可信发布入口。
5. 第10—11章：查询下钻及完整验收要求。
6. 第12—13章：正式来源、版本关系及55项定义登记。

配套文件：[老师版说明书](02_数据仓库与分析指标设计说明书_老师版_V1.0.pdf)、[SQL与下钻验证手册](03_指标SQL查询与下钻验证手册_V1.0.md)、[正式交付清单](00_08-02C_V1.0_正式交付清单.md)。

## 第 1 章：项目分析目标及设计原则

项目以至少 10,000 名模拟角色的实际事件为证据，重建 T01—T05 主线、跨会话行为及钓鱼、派对、农场活动，并支持漏斗、时间、留存、分群、实验及角色下钻。所有结果均须定位批次、快照、规则/配置版本、资格及成员集合。行为指标再追至业务事实与实际事件；generated_role_count 的无行为角色追至 role_profiles、manifest 和批次配置，明确标记“无原始行为事件”，不要求也不伪造 events。数据仓库为四层、14 类逻辑对象；这些对象不必等同于 14 张物理数据库表。当前交付可以使用文件或派生视图，SQL 示例仅为 MySQL 8 阅读参考。

**一致性原则：**原始事件只记录实际发生的行为；业务状态由合法证据和时间推导；指标须以明确实体粒度与窗口计算。不同批次以 `batch_id` 隔离，同批重算以 `snapshot_id` 隔离。历史快照、迟到日志和不可变基础输入依现行规范处理。用户本次确认的 L4 新字段及指标在本稿中单独标注，不能倒写为旧规范原有内容。

## 第 2 章：四层数据仓库整体架构

`manifest` 连接批次配置与生成结果；`role_profiles` 提供批次角色人口基表；`events` 是十字段原始证据；六类 L3 事实在快照内重建合法业务路径；`role_features` 在同批快照下保留每位生成角色的行为特征；`metric_results` 对确定窗口、筛选、分群及指标版本保存结果和成员引用。`role_profiles → events → L3 → role_features/metric_results` 的路径可以按事实粒度下钻，不能把报名、尝试或轮次直接压成角色事件数。

| 层 | 对象 | 记录粒度 | 主键或身份 | 主要关联 | 用途 | 来源 |
|---|---|---|---|---|---|---|
| L1 | manifest | 一次生成批次 | batch_id | 批次关联所有对象 | 版本、随机、截止 | [08-01 3.1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-01_数据对象清单与表粒度关联设计_V1.0.md)；[08-02A 2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) |
| L1 | scenario_configs | 一套版本化场景配置 | batch_config_version + 规范化模块路径/完整配置摘要（第3章布局） | 生成器和事实按同批配置 | 玩法及 D01—D05 参数 | [08-01 3.2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-01_数据对象清单与表粒度关联设计_V1.0.md)；[07-03 12](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| L1 | party_slots | 同批一计划场次 | (batch_id,party_slot_id) | 对局映射、报名 target_id | 排期和报名资格 | [08-01 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-01_数据对象清单与表粒度关联设计_V1.0.md)；[07-04-04 2.7](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| L1 | party_instance_registry | 同批一实际对局 | (batch_id,party_instance_id) | (batch_id,party_slot_id)→party_slots | 场次与入场映射 | [08-01 3.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-01_数据对象清单与表粒度关联设计_V1.0.md)；[07-04-04 3.3](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| L2 | role_profiles | 同批一角色 | (batch_id,role_id) | batch_id→manifest；供事件/事实关联 | 初始化画像及可玩时间 | [08-02A 3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) |
| L2 | events | 同批一实际事件 | (batch_id,event_id) | (batch_id,role_id)→画像；session_id→会话 | 十类原始行为证据 | [08-02A 4—5](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) |
| L3 | session_facts | 同快照一角色一会话 | (batch_id,snapshot_id,role_id,session_id) | LoginRole、SessionEnd→会话 | 合法会话、时长、事件数 | [08-02B-1 2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| L3 | task_facts | 同快照一有效首登角色一任务 | (batch_id,snapshot_id,role_id,task_id) | TaskStart/Progress/Complete及场景事件 | 任务状态、进度、时间 | [08-02B-1 3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| L3 | fishing_attempt_facts | 同快照一次实际尝试 | (batch_id,snapshot_id,event_id) | fishing_attempt→事实 | 教学/自主钓鱼 | [08-02B-2 2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| L3 | party_registration_facts | 同快照一次成功报名 | (batch_id,snapshot_id,registration_event_id) | party_signup→party_slots | 报名、等待、missed | [08-02B-2 3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| L3 | party_session_facts | 同快照一角色一次参与 | (batch_id,snapshot_id,role_id,party_instance_id) | 报名及入场/结束事件→事实 | 入场、离场、结算 | [08-02B-2 4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| L3 | crop_cycle_facts | 同快照一角色一轮种植 | (batch_id,snapshot_id,role_id,crop_cycle_id) | 播种、加速、收割→事实 | 成熟、回访与收割 | [08-02B-3 3—7](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| L4 | role_features | 同批快照一生成角色 | (batch_id,snapshot_id,role_id) | 画像人口基表左联事件/L3 | 75 个行为特征 | 本次确认；[08-01 6.1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-01_数据对象清单与表粒度关联设计_V1.0.md) |
| L4 | metric_results | 同批快照一指标/版本/窗口/筛选/分群 | 见第 7 章八项组合键 | L4/事实→成员→结果 | 31 字段与 55 指标 | 本次确认；[08-01 6.2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-01_数据对象清单与表粒度关联设计_V1.0.md) |

## 第 3 章：L1 规则与配置字段字典

### 3.1 manifest：14 个正式字段

一份 manifest 对应一次生成批次；`batch_id` 为逻辑主键。下表直接继承 08-02A V1.1 的字段名、类型、可空性和定义，不添加物理列。观察与处理截止是批次初始元数据；同批迟到补算的新快照以独立附属元数据承载。

| 字段名 | 类型 | 可空 | 中文名称及用途 | 来源 |
|---|---|---|---|---|
| `batch_id` | string | 否 | 模拟批次唯一编号 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 105 行 |
| `scenario_id` | string | 否 | 业务场景标识 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 106 行 |
| `rule_version` | string | 否 | 业务规则总体版本 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 107 行 |
| `generator_version` | string | 否 | 模拟生成器版本 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 108 行 |
| `batch_config_version` | string | 否 | 生成批次配置版本 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 109 行 |
| `experiment_version` | string | 否 | Baseline 或实验方案版本 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 110 行 |
| `random_implementation_version` | string | 否 | 随机数引擎、种子派生及抽样实现版本 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 111 行 |
| `seed` | integer | 否 | 本批次主随机种子 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 112 行 |
| `timezone` | string | 否 | 时间解释时区 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 113 行 |
| `observation_cutoff_at` | datetime string | 否 | 初始批次观察截止时间 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 114 行 |
| `processing_cutoff_at` | datetime string | 否 | 初始处理接收截止时间 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 115 行 |
| `spec_versions` | object | 否 | 本批使用的正式规格版本集合 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 116 行 |
| `normalized_config_sha256` | string | 否 | 规范化配置内容摘要 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 117 行 |
| `code_version` | string | 否 | 实际执行代码的可追溯版本 | [08-02A 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 118 行 |


### 3.2 scenario_configs：模块路径与分类验证〔C02-C01，已审核规则保留〕

采用模块化 JSON。下面 382 条目录保留审定RC的来源、原始局部路径、类型及值；数组值仍作为原提取的叶节点记录，其元素结构由 CV08 校验。模块文件路径为已审核的物理布局，不新增业务参数。完整地址为“模块文件 + # + JSON Pointer”：局部点路径转换为 / 分隔，数组索引用 /0 等，键中的 ~、/ 分别转义为 ~0、~1；模块边界不可丢弃。例如 T01 与 T02 的 task_id 分别属于各自 task.json。任何跨模块同名键不得以最后写入覆盖。

基线验证顺序：解析为保留精确数值类型的 JSON → 382 路径存在性/类型/显式 null 检查 → 分类约束和跨路径关系 → 与来源确定的已确认基线配置规范化摘要匹配 → 授权变更校验 → 批次完整性锁定。CV00 不是宣称每个示例值是唯一业务合法值；它验证本次实际运行的已授权基线配置。未获批准的 Variant 覆盖默认拒绝，不要求用户逐条发明 382 个范围。

| 类别 | 可执行规则 | 依据/边界 |
|---|---|---|
| CV00 基线与结构 | 基线列出的节点必须存在，类型一致，null 只在显式允许节点出现；所有数字有限；未知节点或遗漏模块拒绝；基线值与已批准源配置的规范化值逐项一致。 | 本轮校验方案；不把示例值升为所有实验的唯一范围。 |
| CV01 标识符及引用 | 非空标识符按相应注册表/任务链精确匹配；event_name 只十类；action_id 按六类动作；task_id T01—T05；model_ref 指向 07-03 同名模型。标识与展示名称分开。 | [07-02](../../01_现行正式规范/01_公共规则/07-02_十类事件Schema与行为状态约束_V1.4.md)；[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| CV02 时间、时长与窗口 | Asia/Shanghai；HH:mm 值合法，窗口开始<结束且顺序/重叠遵守个人时间规则；秒/分钟单位显式换算；实际工作/操作时长正值；偏移和噪声允许负值，不能套非负时长规则。 | [07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)；T01—T05 |
| CV03 概率与分布 | 实际概率路径（如catch_probability.base/min_probability/max_probability）在[0,1]，惩罚/奖励系数按CV05而非概率范围；进度比例在[0,1]；Beta 均值严格(0,1)、concentration>0；三角分布按实际字段组min/mode/max、min_seconds/mode_seconds/max_seconds或min_minutes/mode_minutes/max_minutes验证次序，合法时长为正；不得把字段别名混为不存在的键；均匀整数 min<=max，noise 可为负；截断正态 std>0 且 min<=mean<=max；概率截断下限<=上限。 | [07-03 §12](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)；[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| CV04 画像权重 | persona_mix 四画像权重非负、精确十进制和为1；模板权重数组与 template_order 一一对应、非负且和为1；画像分配使用最大余数法。 | [07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| CV05 行为模型系数 | D01—D05 的 intercept/base_score、trait/context 权重为有限数；允许负系数；softmax temperature>0；权重键必须属于对应输入；不把回归权重当概率限制为[0,1]；本轮不改变系数。 | [07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| CV06 阈值与计数 | 计数/级别为整数且遵守各任务初始值、步长和目标；计数非负，正目标为正；retry.max_attempts=null 保留无限重试语义，不强改为0。 | [07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)；[07-04-02](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md)；[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| CV07 枚举值 | 状态、上下文、事件、动作、分布名、模型名依现行注册取值；布尔严格 JSON boolean；task_name 属展示字符串，不由当前中文示例推定全局唯一枚举。 | [07-02](../../01_现行正式规范/01_公共规则/07-02_十类事件Schema与行为状态约束_V1.4.md)；各来源模块 |
| CV08 数组、顺序与结构 | 设施/升级/步骤 ID 唯一；T01六设施、T02七次连续升级、T03三步骤关系一致；时间模板权重按 template_order；已注册动作列表不得包含未启用活动。数组有业务顺序则不排序改义。 | [07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)；T01—T05 |
| CV09 特殊玩法 | T01目标6且工作量按已确认六组配置；T02 1→8七次；T03 0→1→2→3、首次99%、递减与补偿原式；T04每日15场、900秒、60秒入场资格、最多一个有效报名；T05基线86400秒、300秒、单轮最多一次可选即时加速、实际收割才完成。派对等待/离场引用系数须与07-03一致。 | [07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)—[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)；[08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| CV10 Baseline/Variant | 所有路径默认不允许实验覆盖。覆盖清单必须绑定规范化完整路径、批准规则/实验版本、旧值和新值及适用约束；变更后新 batch_id 并重算摘要。P0-01 允许已获批准的自然成长配置实验被事实层正确读取，不等于本轮批准任何数值；提示延迟300秒未批准实验变更。 | [08-02A §批次完整性](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)；[08-02B-3 §P0-01](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |

| 来源模块 | 模块物理路径 | 原始局部叶路径 | 已确认基线/原 JSON 值 | JSON 类型 | 校验类别 | 存在性与授权 | 业务作用 | 正式来源 |
|---|---|---|---|---|---|---|---|---|
| 07-03 | scenario_configs/07-03/section-12.1.json | persona_mix.explorer | 0.3 | number | CV04 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 画像占比 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | persona_mix.efficient | 0.25 | number | CV04 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 画像占比 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | persona_mix.casual | 0.3 | number | CV04 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 画像占比 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | persona_mix.social | 0.15 | number | CV04 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 画像占比 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.distribution | "beta" | string | CV03 + CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.concentration | 12 | integer | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.explorer.engagement | 0.7 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.explorer.patience | 0.65 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.explorer.goal_orientation | 0.5 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.explorer.exploration_preference | 0.85 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.explorer.social_preference | 0.45 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.explorer.acceleration_preference | 0.35 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.efficient.engagement | 0.7 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.efficient.patience | 0.55 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.efficient.goal_orientation | 0.9 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.efficient.exploration_preference | 0.35 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.efficient.social_preference | 0.3 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.efficient.acceleration_preference | 0.8 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.casual.engagement | 0.42 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.casual.patience | 0.43 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.casual.goal_orientation | 0.38 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.casual.exploration_preference | 0.55 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.casual.social_preference | 0.42 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.casual.acceleration_preference | 0.45 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.social.engagement | 0.65 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.social.patience | 0.6 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.social.goal_orientation | 0.5 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.social.exploration_preference | 0.45 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.social.social_preference | 0.9 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.1.json | trait_sampling.means.social.acceleration_preference | 0.45 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 稳定特征抽样 | [07-03 12.1](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | timezone | "Asia/Shanghai" | string | CV02 + CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 时间解释 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.weekday_evening.weekday_windows | [["19:00","23:00"]] | array | CV02 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.weekday_evening.weekend_windows | [["14:00","23:00"]] | array | CV02 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.weekday_evening.weekday_budget_minutes | 150 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.weekday_evening.weekend_budget_minutes | 210 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.weekend_focus.weekday_windows | [["20:30","22:00"]] | array | CV02 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.weekend_focus.weekend_windows | [["10:00","12:00"],["15:00","22:00"]] | array | CV02 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.weekend_focus.weekday_budget_minutes | 45 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.weekend_focus.weekend_budget_minutes | 240 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.short_sessions.weekday_windows | [["12:00","12:30"],["20:00","21:00"]] | array | CV02 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.short_sessions.weekend_windows | [["10:00","11:00"],["19:00","21:00"]] | array | CV02 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.short_sessions.weekday_budget_minutes | 45 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.short_sessions.weekend_budget_minutes | 75 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.flexible.weekday_windows | [["10:00","12:00"],["14:00","18:00"],["19:00","23:00"]] | array | CV02 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.flexible.weekend_windows | [["10:00","12:00"],["14:00","18:00"],["19:00","23:00"]] | array | CV02 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.flexible.weekday_budget_minutes | 200 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.templates.flexible.weekend_budget_minutes | 240 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.persona_template_weights.explorer | [0.35,0.2,0.1,0.35] | array | CV04 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.persona_template_weights.efficient | [0.45,0.25,0.1,0.2] | array | CV04 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.persona_template_weights.casual | [0.2,0.25,0.35,0.2] | array | CV04 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.persona_template_weights.social | [0.45,0.15,0.05,0.35] | array | CV04 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.template_order | ["weekday_evening","weekend_focus","short_sessions","flexible"] | array | CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.shift_minutes | [-30,-20,-10,0,10,20,30] | array | CV02 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.scale_distribution | "truncated_normal" | string | CV03 + CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.scale_mean | 1 | integer | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.scale_std | 0.15 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.scale_min | 0.7 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.scale_max | 1.3 | number | CV03 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | availability.first_login_min_remaining_minutes | 5 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 可玩窗口/预算 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | session_model.duration_distribution | "triangular" | string | CV03 + CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话时长 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | session_model.min_minutes | 10 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话时长 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | session_model.mode_minutes | 40 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话时长 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | session_model.max_minutes | 110 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话时长 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | session_model.engagement_intercept | 0.6 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话时长 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.2.json | session_model.engagement_coefficient | 0.8 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话时长 | [07-03 12.2](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | return_login.model | "logistic" | string | CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 回访决策 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | return_login.intercept | -1.35 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 回访决策 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | return_login.trait_weights.engagement | 1.1 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 回访决策 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | return_login.trait_weights.goal_orientation | 0.65 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 回访决策 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | return_login.context_weights.has_pending_task | 0.6 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 回访决策 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | return_login.context_weights.recent_frustration | -0.65 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 回访决策 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | return_login.context_weights.is_weekend | 0.3 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 回访决策 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | extra_login.model | "logistic" | string | CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 同日额外登录 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | extra_login.intercept | -2 | integer | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 同日额外登录 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | extra_login.trait_weights.engagement | 0.9 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 同日额外登录 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | extra_login.context_weights.has_pending_task | 0.4 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 同日额外登录 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | extra_login.context_weights.daily_budget_remaining_ratio | 1 | integer | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 同日额外登录 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | extra_login.context_weights.recent_frustration | -0.65 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 同日额外登录 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | extra_login.context_weights.sessions_completed_today | -0.65 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 同日额外登录 D01 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | login_opportunity.generation_unit | "availability_window" | string | CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 登录机会 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | login_opportunity.daily_probability_allocation | "independent_window_normalized" | string | CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 登录机会 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.3.json | login_opportunity.allow_multiple_sessions_per_day | true | boolean | CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 登录机会 | [07-03 12.3](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | decision_id | "session_action" | string | CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | model | "softmax" | string | CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | temperature | 1 | integer | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.advance_mainline.base_score | 0.4 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.advance_mainline.trait_weights.goal_orientation | 1.4 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.advance_mainline.trait_weights.engagement | 0.7 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.advance_mainline.trait_weights.patience | 0.15 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.advance_mainline.context_weights.fatigue | -0.5 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.advance_mainline.context_weights.progress_near_completion | 0.6 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.advance_mainline.context_weights.wait_pressure | -0.55 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.explore_optional.base_score | -0.15 | number | CV05 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.explore_optional.trait_weights.exploration_preference | 1.6 | number | CV05 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.explore_optional.trait_weights.engagement | 0.3 | number | CV05 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.explore_optional.context_weights.fatigue | -0.5 | number | CV05 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.social_optional.base_score | -0.4 | number | CV05 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.social_optional.trait_weights.social_preference | 1.7 | number | CV05 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.social_optional.trait_weights.engagement | 0.25 | number | CV05 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.social_optional.context_weights.fatigue | -0.4 | number | CV05 + CV08 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.wait.base_score | -0.55 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.wait.trait_weights.patience | 1 | integer | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.wait.trait_weights.engagement | 0.35 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.wait.context_weights.wait_pressure | -0.75 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.wait.context_weights.recent_frustration | -0.35 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.end_session.base_score | -1 | integer | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.end_session.trait_weights.engagement | -0.8 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.end_session.trait_weights.patience | -0.35 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.end_session.context_weights.fatigue | 1.4 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.end_session.context_weights.remaining_time_ratio | -1.2 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.4.json | actions.end_session.context_weights.recent_frustration | 0.85 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 会话动作 D02 | [07-03 12.4](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | farm_boost.model | "logistic" | string | CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 农场加速 D03 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | farm_boost.intercept | -0.65 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 农场加速 D03 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | farm_boost.trait_weights.acceleration_preference | 1.8 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 农场加速 D03 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | farm_boost.trait_weights.goal_orientation | 0.75 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 农场加速 D03 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | farm_boost.trait_weights.patience | -0.4 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 农场加速 D03 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | farm_boost.context_weights.wait_pressure | 0.8 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 农场加速 D03 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_wait.model | "logistic" | string | CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对等待 D04 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_wait.intercept | -0.35 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对等待 D04 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_wait.trait_weights.patience | 1.3 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对等待 D04 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_wait.trait_weights.social_preference | 0.9 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对等待 D04 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_wait.trait_weights.goal_orientation | 0.5 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对等待 D04 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_wait.context_weights.wait_pressure | -1.1 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对等待 D04 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_wait.context_weights.fatigue | -0.5 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对等待 D04 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_wait.max_wait_step_seconds | 600 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对等待 D04 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_leave.model | "logistic" | string | CV07 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对离场 D05 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_leave.intercept | -2.7 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对离场 D05 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_leave.trait_weights.social_preference | -1.1 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对离场 D05 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_leave.trait_weights.patience | -0.75 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对离场 D05 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_leave.context_weights.fatigue | 1.2 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对离场 D05 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_leave.context_weights.recent_frustration | 0.8 | number | CV05 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对离场 D05 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-03 | scenario_configs/07-03/section-12.5.json | party_leave.check_interval_seconds | 300 | integer | CV02 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | 派对离场 D05 | [07-03 12.5](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | task_id | "T01" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | task_name | "乐园设施建设" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | initial_status | "available" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | progress.key | "facility_count" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | progress.initial_value | 0 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | progress.target_value | 6 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | progress.step_increment | 1 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[0].id | "F01" | string | CV01 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[0].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[0].work_seconds.min | 60 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[0].work_seconds.mode | 120 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[0].work_seconds.max | 240 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[1].id | "F02" | string | CV01 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[1].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[1].work_seconds.min | 75 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[1].work_seconds.mode | 150 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[1].work_seconds.max | 270 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[2].id | "F03" | string | CV01 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[2].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[2].work_seconds.min | 90 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[2].work_seconds.mode | 180 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[2].work_seconds.max | 300 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[3].id | "F04" | string | CV01 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[3].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[3].work_seconds.min | 100 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[3].work_seconds.mode | 210 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[3].work_seconds.max | 330 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[4].id | "F05" | string | CV01 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[4].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[4].work_seconds.min | 120 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[4].work_seconds.mode | 240 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[4].work_seconds.max | 360 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[5].id | "F06" | string | CV01 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[5].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[5].work_seconds.min | 150 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[5].work_seconds.mode | 300 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | facilities[5].work_seconds.max | 450 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | partial_work.enabled | true | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | partial_work.progress_persists_across_sessions | true | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | partial_work.event_name | "ActionPerformed" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | partial_work.action_id | "task_work_segment" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | eligible_session_actions | ["advance_mainline","end_session"] | array | CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | completion.progress_key | "facility_count" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | completion.target_value | 6 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | completion.event_name | "TaskComplete" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | completion.next_task | "T02" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-01 | scenario_configs/07-04-01/task.json | completion.next_task_status | "available" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T01 六设施与工作量 | [07-04-01 九](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | task_id | "T02" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | task_name | "地心引导" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | prerequisite.task_id | "T01" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | prerequisite.status | "completed" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | progress.key | "core_level" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | progress.initial_value | 1 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | progress.target_value | 8 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | progress.step_increment | 1 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[0].from_level | 1 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[0].to_level | 2 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[0].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[0].work_seconds.min | 60 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[0].work_seconds.mode | 120 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[0].work_seconds.max | 210 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[1].from_level | 2 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[1].to_level | 3 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[1].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[1].work_seconds.min | 90 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[1].work_seconds.mode | 180 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[1].work_seconds.max | 300 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[2].from_level | 3 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[2].to_level | 4 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[2].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[2].work_seconds.min | 120 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[2].work_seconds.mode | 240 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[2].work_seconds.max | 390 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[3].from_level | 4 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[3].to_level | 5 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[3].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[3].work_seconds.min | 150 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[3].work_seconds.mode | 300 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[3].work_seconds.max | 480 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[4].from_level | 5 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[4].to_level | 6 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[4].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[4].work_seconds.min | 180 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[4].work_seconds.mode | 360 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[4].work_seconds.max | 570 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[5].from_level | 6 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[5].to_level | 7 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[5].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[5].work_seconds.min | 240 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[5].work_seconds.mode | 450 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[5].work_seconds.max | 690 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[6].from_level | 7 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[6].to_level | 8 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[6].work_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[6].work_seconds.min | 300 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[6].work_seconds.mode | 600 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | level_upgrades[6].work_seconds.max | 900 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | work_segments.distribution | "triangular" | string | CV03 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | work_segments.min_seconds | 45 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | work_segments.mode_seconds | 120 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | work_segments.max_seconds | 300 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | work_segments.persist_partial_work | true | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | work_segments.partial_event_name | "ActionPerformed" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | work_segments.partial_action_id | "task_work_segment" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | eligible_session_actions | ["advance_mainline","end_session"] | array | CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | optional_actions_source | "activity_registry" | string | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | completion.progress_key | "core_level" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | completion.target_value | 8 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | completion.event_name | "TaskComplete" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | completion.next_task | "T03" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-02 | scenario_configs/07-04-02/task.json | completion.next_task_status | "available" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T02 升级与工作量 | [07-04-02 十一](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | task_id | "T03" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | task_name | "首次钓鱼" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | prerequisite.task_id | "T02" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | prerequisite.status | "completed" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | progress.key | "fishing_step" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | progress.initial_value | 0 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | progress.target_value | 3 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | progress.step_increment | 1 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[0].step_id | "catch" | string | CV01 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[0].from_value | 0 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[0].to_value | 1 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[0].action_id | "fishing_attempt" | string | CV01 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[0].success_event | "TaskProgress" | string | CV01 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[1].step_id | "return" | string | CV01 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[1].from_value | 1 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[1].to_value | 2 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[1].duration_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[1].duration_seconds.min | 20 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[1].duration_seconds.mode | 35 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[1].duration_seconds.max | 65 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[2].step_id | "delivery" | string | CV01 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[2].from_value | 2 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[2].to_value | 3 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[2].duration_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[2].duration_seconds.min | 15 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[2].duration_seconds.mode | 30 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | steps[2].duration_seconds.max | 50 | integer | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | catch_probability.model | "environment_and_experience" | string | CV03 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | catch_probability.base | 0.99 | number | CV03 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | catch_probability.success_count_penalty | 0.075 | number | CV03 + CV05 + CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | catch_probability.failure_count_penalty | 0.015 | number | CV03 + CV05 + CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | catch_probability.experience_bonus | 0.005 | number | CV03 + CV05 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | catch_probability.experience_count_cap | 5 | integer | CV03 + CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | catch_probability.min_probability | 0.55 | number | CV03 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | catch_probability.max_probability | 0.99 | number | CV03 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | attempt_duration_seconds.model | "environment_and_experience" | string | CV02 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | attempt_duration_seconds.base | 30 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | attempt_duration_seconds.environment_amplitude | 55 | integer | CV02 + CV05 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | attempt_duration_seconds.environment_growth_rate | 1.25 | number | CV02 + CV05 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | attempt_duration_seconds.failure_penalty_seconds | 8 | integer | CV02 + CV05 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | attempt_duration_seconds.experience_reduction_seconds | 2 | integer | CV02 + CV05 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | attempt_duration_seconds.experience_count_cap | 5 | integer | CV02 + CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | attempt_duration_seconds.noise.distribution | "uniform_integer" | string | CV02 + CV03 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | attempt_duration_seconds.noise.min | -3 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | attempt_duration_seconds.noise.max | 3 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | retry.enabled | true | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | retry.max_attempts | null | null（当前基线显式值；见CV01/CV06/CV09） | CV06 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | retry.persist_attempt_history | true | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | retry.require_complete_attempt | true | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | free_fishing.enabled | true | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | free_fishing.unlock_condition | "first_tutorial_catch_success" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | free_fishing.persists_after_task_completion | true | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | free_fishing.activity_id | "free_fishing" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | free_fishing.spot_id | "tutorial_pond" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | free_fishing.action_id | "fishing_attempt" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | free_fishing.task_id | null | null（当前基线显式值；见CV01/CV06/CV09） | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | free_fishing.shared_environment_counters | true | boolean | CV06 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | eligible_session_actions | ["advance_mainline","end_session"] | array | CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | optional_actions_source | "activity_registry" | string | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | completion.progress_key | "fishing_step" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | completion.target_value | 3 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | completion.event_name | "TaskComplete" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | completion.next_task | "T04" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-03 | scenario_configs/07-04-03/task.json | completion.next_task_status | "available" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T03 钓鱼与环境 | [07-04-03 十二](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | task_id | "T04" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | task_name | "派对教学" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | prerequisite.task_id | "T03" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | prerequisite.status | "completed" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | schedule.timezone | "Asia/Shanghai" | string | CV02 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | schedule.daytime_start_times | ["12:00","15:00","18:00"] | array | CV02 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | schedule.evening.start | "19:00" | string | CV02 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | schedule.evening.last_start | "22:40" | string | CV02 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | schedule.evening.interval_minutes | 20 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | schedule.party_duration_seconds | 900 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | registration.action_id | "party_signup" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | registration.target_type | "party_slot" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | registration.action_seconds | 5 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | registration.max_advance_minutes | 180 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | registration.max_active_registrations | 1 | integer | CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | registration.entry_mode | "scheduled_auto" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | registration.entry_min_remaining_seconds | 60 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | waiting.model_ref | "party_wait" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | waiting.max_wait_step_seconds | 600 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | waiting.event_action_id | "wait_segment" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | participation.model_ref | "party_leave" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | participation.leave_check_interval_seconds | 300 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | participation.completed_end_reason | "completed" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | participation.early_leave_end_reason | "left" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | progress_ratio.not_started | 0 | integer | CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | progress_ratio.in_progress_unregistered | 0 | integer | CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | progress_ratio.registered | 0.25 | number | CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | progress_ratio.participating | 0.75 | number | CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | progress_ratio.retry_required | 0 | integer | CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | progress_ratio.completed | 1 | integer | CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | completion.condition | "tutorial_party_normal_settlement" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | completion.event_name | "TaskComplete" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | completion.next_task | "T05" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-04 | scenario_configs/07-04-04/task.json | completion.next_task_status | "available" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T04 排期、报名及参与 | [07-04-04 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | task_id | "T05" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | task_name | "农场教学" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | prerequisite.task_id | "T04" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | prerequisite.status | "completed" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | tutorial_crop.crop_id | "wheat" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | tutorial_crop.activity_context | "task" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | tutorial_crop.task_id | "T05" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | tutorial_crop.crop_cycles_required | 1 | integer | CV06 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | tutorial_crop.natural_growth_seconds | 86400 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | planting.event_name | "PlantResult" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | planting.duration_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | planting.duration_seconds.min | 15 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | planting.duration_seconds.mode | 30 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | planting.duration_seconds.max | 60 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | acceleration.enabled | true | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | acceleration.model_ref | "farm_boost" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | acceleration.tutorial_prompt_delay_seconds | 300 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | acceleration.initial_tutorial_uses | 1 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | acceleration.max_uses_per_crop_cycle | 1 | integer | CV06 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | acceleration.effect | "instant_maturity" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | acceleration.action_id | "use_acceleration" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | acceleration.active_seconds | 5 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | acceleration.optional | true | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | harvesting.event_name | "HarvestResult" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | harvesting.requires_mature_crop | true | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | harvesting.requires_online | true | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | harvesting.automatic | false | boolean | CV07 + CV08 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | harvesting.duration_seconds.distribution | "triangular" | string | CV02 + CV03 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | harvesting.duration_seconds.min | 10 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | harvesting.duration_seconds.mode | 25 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | harvesting.duration_seconds.max | 45 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | waiting.action_id | "wait_segment" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | waiting.target_type | "crop_cycle" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | waiting.max_wait_step_seconds | 600 | integer | CV02 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | progress_ratio.not_planted | 0 | integer | CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | progress_ratio.growing | 0.25 | number | CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | progress_ratio.ready | 0.8 | number | CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | progress_ratio.harvested | 1 | integer | CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | completion.condition | "tutorial_crop_harvested" | string | CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | completion.event_name | "TaskComplete" | string | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |
| 07-04-05 | scenario_configs/07-04-05/task.json | completion.next_task | null | null（当前基线显式值；见CV01/CV06/CV09） | CV01 + CV07 + CV09 + CV10 | 基线必需（含显式 null）；按 CV00/CV10 验证授权覆盖 | T05 种植、加速及收割 | [07-04-05 十七](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) |

**跨模块连接：**T04 waiting.model_ref=party_wait、participation.model_ref=party_leave，T05 acceleration.model_ref=farm_boost；对应时长与 07-03 模型的检查周期须一致。任务模块读取 natural_growth_seconds / tutorial_prompt_delay_seconds 时经所属 batch_id 解析到 T05 模块，生成与事实计算必须使用同一完整配置摘要。规范未给通用实验上下界的路径只能验证基线及已授权覆盖；禁止把当前值暗定为唯一合法范围。

### 3.3 party_slots：本次确认的六字段物理契约

粒度为同批一个计划场次；主键 `(batch_id,party_slot_id)`。`scheduled_end_at`、`duration_seconds` 与合法日程按 T04 V1.2；首版每日 15 场、每场 900 秒。

| 字段 | 类型 | 可空 | 定义 |
|---|---|---|---|
| batch_id | string | 否 | 所属模拟批次 |
| party_slot_id | string | 否 | 计划场次身份 |
| scheduled_start_at | datetime | 否 | 计划开场 |
| scheduled_end_at | datetime | 否 | 计划正常结束 |
| duration_seconds | integer | 否 | 场次时长 |
| schedule_version | string | 否 | 排期配置版本 |


### 3.4 party_instance_registry：本次确认的六字段物理契约

粒度为同批一个实际对局；主键 `(batch_id,party_instance_id)`；外键 `(batch_id,party_slot_id) → party_slots`。首版一个合法场次确定性映射一局，不能缺映射仍推断入场或 missed。

| 字段 | 类型 | 可空 | 定义 |
|---|---|---|---|
| batch_id | string | 否 | 所属模拟批次 |
| party_instance_id | string | 否 | 实际对局身份 |
| party_slot_id | string | 否 | 对应计划场次 |
| scheduled_start_at | datetime | 否 | 对局计划开始 |
| scheduled_end_at | datetime | 否 | 对局正常结束 |
| theme_id | string | 是 | 派对主题，当前可为 null |

## 第 4 章：L2 角色画像与原始日志字典

### 4.1 role_profiles：14 个初始化字段

粒度与主键为 `(batch_id,role_id)`。同批一账号一角色，`persona_id` 仅可为 explorer、efficient、casual、social；六项稳定特征为有限 0—1 数值。画像与可玩时间来自初始化，后续完成数、钓鱼数、派对数等只能由实际事件派生。跨批次即使 `role_id` 相同，也不能合并成一条角色历史。

| 字段名 | JSON 逻辑类型 | 建议物理类型 | 可空 | 含义 | 来源 |
|---|---|---|---|---|---|
| `batch_id` | string | string | 否 | 模拟批次 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 313 行 |
| `role_id` | integer | int64 | 否 | 十位角色编号 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 314 行 |
| `account` | string | string | 否 | 账号标识 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 315 行 |
| `role_name` | string | string | 否 | 角色名称 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 316 行 |
| `persona_id` | string | string | 否 | 玩家画像类别 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 317 行 |
| `engagement` | number | float64 | 否 | 投入程度 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 318 行 |
| `patience` | number | float64 | 否 | 耐心程度 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 319 行 |
| `goal_orientation` | number | float64 | 否 | 目标导向 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 320 行 |
| `exploration_preference` | number | float64 | 否 | 探索偏好 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 321 行 |
| `social_preference` | number | float64 | 否 | 社交偏好 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 322 行 |
| `acceleration_preference` | number | float64 | 否 | 加速偏好 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 323 行 |
| `availability_profile_id` | string | string | 否 | 可玩时间模板 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 324 行 |
| `schedule_shift_minutes` | integer | int32 | 否 | 个人时间窗口偏移 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 325 行 |
| `availability_scale` | number | float64 | 否 | 个人日预算倍率 | [08-02A 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 326 行 |


### 4.2 events：恰好十个顶层字段

粒度为同批一条实际发生的事件。原始 JSON 不含 `batch_id` 顶层字段；加载时由所属批次 manifest 关联。事件唯一键 `(batch_id,event_id)`，同角色顺序键 `(batch_id,role_id,event_seq)`，会话键 `(batch_id,role_id,session_id)`。`details` 必须为对象，事件专属字段不能提升到顶层。

| 字段 | JSON 类型 | 必填 | 允许 null | 中文名称 | 来源 |
|---|---|---|---|---|---|
| `ts` | string | 是 | 否 | 事件发生时间 | [08-02A 4.2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 492 行 |
| `account` | string | 是 | 否 | 账号标识 | [08-02A 4.2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 493 行 |
| `role_id` | integer | 是 | 否 | 角色编号 | [08-02A 4.2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 494 行 |
| `role_name` | string | 是 | 否 | 角色名称 | [08-02A 4.2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 495 行 |
| `event_name` | string | 是 | 否 | 事件类型 | [08-02A 4.2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 496 行 |
| `event_id` | string | 是 | 否 | 唯一事件编号 | [08-02A 4.2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 497 行 |
| `session_id` | string | 是 | 否 | 登录会话编号 | [08-02A 4.2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 498 行 |
| `event_seq` | integer | 是 | 否 | 角色事件顺序编号 | [08-02A 4.2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 499 行 |
| `ingested_at` | string | 是 | 否 | 事件接收时间 | [08-02A 4.2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 500 行 |
| `details` | object | 是 | 否 | 事件专属内容 | [08-02A 4.2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) 第 501 行 |


十类 `event_name`：LoginRole、SessionEnd、TaskStart、TaskProgress、TaskComplete、ActionPerformed、PlantResult、HarvestResult、PartyMatchStart、PartyMatchEnd。六类已登记 `action_id`：use_acceleration、task_work_segment、explore_activity、wait_segment、fishing_attempt、party_signup。事件和动作约束以现行 07-02 V1.4 为准；新 L4 字段不新增原始事件类型。

事件时间为 Asia/Shanghai 的 `YYYY-MM-DD HH:mm:ss`；`ts` 为实际发生，`ingested_at` 为接收且不得早于 `ts`。跨会话事件序号延续，同秒以合法序号排序；重复投递按事件身份去重，冲突内容记录质量异常。未实际发生的行为不得伪造事件。

## 第 5 章：L3 六张业务事实表字典

以下六表逐字段复制现行字典中的正式名称、类型、可空性和定义，并附原文行号。表的主键、事实创建条件与业务状态见每表紧邻的计算规则；不通过字段名推测不存在的原始事件。六表共 113 字段。

### 5.1 `session_facts`（13 字段）

**快照主键：** `(batch_id,snapshot_id,role_id,session_id)`。**来源与计算边界：**LoginRole 建会话；SessionEnd 真实结束；缺失结束保留 end_unobserved，完整时长 null；去重 event_count。 依据 [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。

| 字段 | 逻辑类型 | 可空 | 来源及用途 | 来源 |
|---|---|---|---|---|
| `batch_id` | string | 否 | 事件所属批次 | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 194 行 |
| `snapshot_id` | string | 否 | 所属分析快照 | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 195 行 |
| `role_id` | int64 | 否 | 角色编号 | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 196 行 |
| `session_id` | string | 否 | 登录会话身份 | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 197 行 |
| `session_index` | integer | 否 | 同角色第几次登录 | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 198 行 |
| `login_event_id` | string | 否 | 首次登录事件证据 | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 199 行 |
| `login_at` | datetime | 否 | `LoginRole.ts` | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 200 行 |
| `login_date` | date | 否 | 北京时间登录日期 | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 201 行 |
| `session_end_event_id` | string | 是 | 真实退出事件证据 | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 202 行 |
| `session_end_at` | datetime | 是 | `SessionEnd.ts` | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 203 行 |
| `session_status` | string | 否 | 会话观察状态 | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 204 行 |
| `session_duration_seconds` | integer | 是 | 完整会话实际时长 | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 205 行 |
| `event_count` | integer | 否 | 本快照归属会话的有效事件数量 | [08-02B-1 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 206 行 |

### 5.2 `task_facts`（18 字段）

**快照主键：** `(batch_id,snapshot_id,role_id,task_id)`。**来源与计算边界：**有效首登角色同快照五任务；状态仅 locked/available/in_progress/completed。进度 1.0 可仍 in_progress；合法 TaskComplete 才算正式完成。 依据 [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。

| 字段 | 类型 | 可空 | 含义 | 来源 |
|---|---|---|---|---|
| `batch_id` | string | 否 | 所属批次 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 328 行 |
| `snapshot_id` | string | 否 | 所属分析快照 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 329 行 |
| `role_id` | int64 | 否 | 角色编号 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 330 行 |
| `task_id` | string | 否 | 主线任务标识 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 331 行 |
| `task_status` | string | 否 | 当前任务四状态 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 332 行 |
| `unlocked_at` | datetime | 是 | 实际解锁时刻 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 333 行 |
| `started_at` | datetime | 是 | 实际任务开始 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 334 行 |
| `completed_at` | datetime | 是 | 实际任务完成 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 335 行 |
| `start_event_id` | string | 是 | `TaskStart` 证据 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 336 行 |
| `complete_event_id` | string | 是 | `TaskComplete` 证据 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 337 行 |
| `progress_key` | string | 是 | T01—T03 的进度键 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 338 行 |
| `progress_value` | integer | 是 | 当前业务进度值 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 339 行 |
| `progress_ratio` | float64 | 否 | 标准化进度，0—1 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 340 行 |
| `elapsed_seconds` | integer | 是 | 完整任务自然经过时间 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 341 行 |
| `elapsed_until_snapshot_seconds` | integer | 是 | 截至当前快照状态时点的自然经过时间 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 342 行 |
| `task_active_seconds` | integer | 是 | 任务唯一有效操作秒数；必要计时证据缺失时为 null | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 343 行 |
| `task_wait_seconds` | integer | 否 | 任务实际主动等待秒数 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 344 行 |
| `sessions_touched_count` | integer | 否 | 任务生命周期涉及的有效会话数 | [08-02B-1 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) 第 345 行 |

### 5.3 `fishing_attempt_facts`（17 字段）

**快照主键：** `(batch_id,snapshot_id,event_id)`。**来源与计算边界：**实际 ActionPerformed(fishing_attempt) 一条对应一尝试，成功失败均记录；task/free 由上下文区分，自主不推进 T03。 依据 [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)。

| 字段名 | 类型 | 可空 | 定义 | 来源 |
|---|---|---|---|---|
| `batch_id` | string | 否 | 所属模拟批次 | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 126 行 |
| `snapshot_id` | string | 否 | 所属分析快照 | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 127 行 |
| `role_id` | int64 | 否 | 角色编号 | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 128 行 |
| `event_id` | string | 否 | 钓鱼操作原始事件 ID | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 129 行 |
| `session_id` | string | 否 | 实际操作所属会话 | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 130 行 |
| `attempted_at` | datetime | 否 | 钓鱼尝试实际结束时间 | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 131 行 |
| `activity_context` | string | 否 | `task` 或 `free` | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 132 行 |
| `task_id` | string | 是 | 教学为 `T03`，自主为 null | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 133 行 |
| `target_id` | string | 否 | 教学任务或钓鱼点标识 | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 134 行 |
| `attempt_index_total` | integer | 否 | 本角色累计第几次钓鱼尝试 | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 135 行 |
| `attempt_index_context` | integer | 否 | 当前教学或自主类别中的第几次尝试 | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 136 行 |
| `prior_successful_catches` | integer | 否 | 本次尝试前累计成功钓获数 | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 137 行 |
| `prior_failed_attempts` | integer | 否 | 本次尝试前累计失败数 | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 138 行 |
| `outcome` | string | 否 | `success` 或 `failed` | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 139 行 |
| `is_success` | boolean | 否 | 是否实际钓获成功 | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 140 行 |
| `active_seconds` | integer | 是 | 本次实际操作秒数；外部记录缺少可验证计时证据时为 null | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 141 行 |
| `tutorial_catch_progress_event_id` | string | 是 | 首次教学钓获成功对应的进度事件 | [08-02B-2 2.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 142 行 |

### 5.4 `party_registration_facts`（18 字段）

**快照主键：** `(batch_id,snapshot_id,registration_event_id)`。**来源与计算边界：**合法成功 party_signup 建事实；报名、场次、对局映射与入场独立；missed 是满足 F01 双截止及证据资格后的快照派生状态。 依据 [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)。

| 字段名 | 类型 | 可空 | 定义 | 来源 |
|---|---|---|---|---|
| `batch_id` | string | 否 | 模拟批次 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 355 行 |
| `snapshot_id` | string | 否 | 分析快照 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 356 行 |
| `role_id` | int64 | 否 | 角色编号 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 357 行 |
| `registration_event_id` | string | 否 | 成功报名原始事件 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 358 行 |
| `signup_session_id` | string | 否 | 报名时所属会话 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 359 行 |
| `party_slot_id` | string | 否 | 报名场次编号 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 360 行 |
| `signup_at` | datetime | 否 | 报名操作实际完成时间 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 361 行 |
| `scheduled_start_at` | datetime | 否 | 场次计划开场时间 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 362 行 |
| `signup_lead_seconds` | integer | 否 | 报名提前量 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 363 行 |
| `registration_status` | string | 否 | 本快照下报名参与状态 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 364 行 |
| `entered_flag` | boolean | 是 | 是否已确认入场 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 365 行 |
| `missed_flag` | boolean | 是 | 是否已确认错过 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 366 行 |
| `party_instance_id` | string | 是 | 实际进入的派对对局 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 367 行 |
| `entry_event_id` | string | 是 | 实际入场事件证据 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 368 行 |
| `entry_at` | datetime | 是 | 实际入场时间 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 369 行 |
| `active_wait_seconds` | integer | 否 | 当前报名关联的实际主动等待秒数 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 370 行 |
| `wait_segment_count` | integer | 否 | 当前报名关联的有效等待片段数量 | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 371 行 |
| `signup_active_seconds` | integer | 是 | 本次报名操作有效秒数；外部记录缺少可验证计时证据时为 null | [08-02B-2 3.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 372 行 |

### 5.5 `party_session_facts`（17 字段）

**快照主键：** `(batch_id,snapshot_id,role_id,party_instance_id)`。**来源与计算边界：**合法报名和 PartyMatchStart 均必需，registration_event_id 非空；孤立先到入场按 F02 待关联，不造正式参与；缺结束不造完整时长。 依据 [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)。

| 字段名 | 类型 | 可空 | 定义 | 来源 |
|---|---|---|---|---|
| `batch_id` | string | 否 | 模拟批次 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 630 行 |
| `snapshot_id` | string | 否 | 分析快照 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 631 行 |
| `role_id` | int64 | 否 | 角色编号 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 632 行 |
| `party_instance_id` | string | 否 | 实际对局编号 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 633 行 |
| `party_slot_id` | string | 否 | 对应计划场次 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 634 行 |
| `registration_event_id` | string | 否 | 当前参与所对应的合法报名事件 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 635 行 |
| `start_event_id` | string | 否 | 实际入场原始事件 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 636 行 |
| `end_event_id` | string | 是 | 实际结束原始事件 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 637 行 |
| `session_id` | string | 否 | 实际入场的登录会话 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 638 行 |
| `started_at` | datetime | 否 | 实际入场时间 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 639 行 |
| `ended_at` | datetime | 是 | 实际结束时间 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 640 行 |
| `end_reason` | string | 是 | `completed`、`left` 或 null | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 641 行 |
| `participation_seconds` | integer | 是 | 已完整观测的实际参与时间 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 642 行 |
| `activity_context` | string | 否 | 业务活动上下文 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 643 行 |
| `task_id` | string | 是 | 教学参与对应 T04 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 644 行 |
| `normal_completion_flag` | boolean | 是 | 是否正常结算 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 645 行 |
| `early_leave_flag` | boolean | 是 | 是否提前离场 | [08-02B-2 4.3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) 第 646 行 |

### 5.6 `crop_cycle_facts`（30 字段）

**快照主键：** `(batch_id,snapshot_id,role_id,crop_cycle_id)`。**来源与计算边界：**合法 PlantResult 才建轮次；配置驱动自然成熟与加速提示；成熟/加速/收割/TaskComplete 分开；成熟后新登录在收割前且同秒遵守 F03。 依据 [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)。

| 字段名 | 逻辑类型 | 可空 | 定义 | 来源 |
|---|---|---|---|---|
| `batch_id` | string | 否 | 所属模拟生成批次 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 237 行 |
| `snapshot_id` | string | 否 | 所属分析快照 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 238 行 |
| `role_id` | int64 | 否 | 角色编号 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 239 行 |
| `crop_cycle_id` | string | 否 | 作物轮次编号 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 240 行 |
| `crop_id` | string | 否 | 作物类型 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 241 行 |
| `activity_context` | string | 否 | 教学或自主种植上下文 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 242 行 |
| `task_id` | string | 是 | 关联主线任务 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 243 行 |
| `plant_event_id` | string | 否 | 实际播种原始事件 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 244 行 |
| `boost_event_id` | string | 是 | 合法成功加速原始事件 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 245 行 |
| `harvest_event_id` | string | 是 | 实际成功收割原始事件 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 246 行 |
| `planted_at` | datetime | 否 | 实际成功播种时间 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 276 行 |
| `natural_mature_at` | datetime | 否 | 按自然成长规则计算的成熟时刻 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 277 行 |
| `boost_available_at` | datetime | 否 | 加速机会开放时间 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 278 行 |
| `boost_used` | boolean | 否 | 截至当前快照是否已合法成功加速 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 279 行 |
| `boost_used_at` | datetime | 是 | 成功加速完成时刻 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 280 行 |
| `effective_mature_at` | datetime | 否 | 依据当前合法事件确定的成熟时刻 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 281 行 |
| `maturity_mode` | string | 是 | 实际成熟方式 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 282 行 |
| `harvested_at` | datetime | 是 | 实际成功收割时间 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 283 行 |
| `crop_status_asof` | string | 否 | 当前快照作物状态 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 284 行 |
| `plant_active_seconds` | integer | 是 | 实际播种操作时间 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 413 行 |
| `boost_active_seconds` | integer | 是 | 实际成功加速操作时间 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 414 行 |
| `harvest_active_seconds` | integer | 是 | 实际收割操作时间 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 415 行 |
| `growth_elapsed_seconds` | integer | 是 | 播种至实际成熟经过时间 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 416 行 |
| `mature_to_harvest_seconds` | integer | 是 | 实际成熟至实际收割时间 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 417 行 |
| `cross_day_maturity_flag` | boolean | 是 | 是否已实际跨自然日成熟 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 418 行 |
| `matured_while_offline_flag` | boolean | 是 | 实际成熟时角色是否离线 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 419 行 |
| `tutorial_completion_flag` | boolean | 是 | 本轮是否已合法完成 T05 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 420 行 |
| `mature_unharvested_seconds_asof` | integer | 是 | 已成熟但未收割时，截至快照的等待时长 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 525 行 |
| `first_login_after_maturity_at` | datetime | 是 | 当前快照中实际成熟后、实际收割前首次合法新登录时间；含自然成熟同秒例外 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 526 行 |
| `maturity_to_first_return_seconds` | integer | 是 | 实际成熟至上述首次合法新登录的非负整数秒数 | [08-02B-3 4.1—4.4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) 第 527 行 |


**跨表计时〔既有确认〕：**任务有效操作可来自 `TaskProgress.details.active_seconds`、非等待 `ActionPerformed.details.active_seconds`、`PlantResult.details.active_seconds`、`HarvestResult.details.active_seconds`，同一操作片段只计一次。`wait_segment.wait_seconds` 为主动等待；任务自然经过时间、派对参与时长、作物成长时间分别计算。必要计时证据缺失时，完整时长保持 null，不用 0 或仅已知片段冒充。T04 合法正常结算或 T05 合法收割已发生而 TaskComplete 尚未纳入快照时，业务进度可为 1.0，但任务仍为 in_progress，完成时间与完成证据仍为 null。依据 07-05 第 1、3 节和 B-1 V1.3 P1-01/P1-03。

**F01—F03〔既有确认〕：**T04 missed 需要成功报名、合法映射、观察和处理截止均严格晚于计划开场、抽取完整、无对应合法入场及未解决关键冲突；先到入场而报名未到保留原始证据与质量记录，不生成正式参与事实。自然成熟与新登录同秒时先推导成熟再处理登录；加速同秒按 event_seq 和会话资格；成熟后的首次回访须在实际收割前。依据 B-2/B-3 V1.3。

## 第 6 章：L4 role_features 字典（正式实施契约）

**本次确认**的字段名单、A—G 分组、粒度与人口基表在此完整展开：每个 (batch_id,snapshot_id,role_id) 一行，包含尚无合法首登的生成角色。下列字段类型、可空建议及部分精确计算解释是 正式实施契约〔C02-L01〕；75字段均已有明确类型和null解释，已审核约定在本正式版中保留。任何缺失证据不得伪造成实际行为。

〔F5/C02-L01〕人口基表校验通过但无事件的角色仍有一行：身份必填，首登标记 false、会话/行为次数为 0，无首登时间及事件证据为 null。其人口血缘到 role_profiles、manifest 和配置结束，记录 no_behavior_event。其余无必要证据或关键冲突的行为特征不得发布为可信的零。第6章当前快照字段不替代第8章 task_168h 或 maturity_24h 窗口重算。

〔C02-Q01〕所有有界资格均使用 observation_cutoff_at >= window_end_at、processing_cutoff_at >= window_end_at，加上完整抽取、输入完整性和无关键冲突；这些只是当前快照资格，不保证未来无迟到。资格尚不成立时 eligible_flag=false；因质量故障不能可信计算的结果阻止发布，不伪造 false。

### 6.1 A｜身份与观察资格：15 字段

来源入口：[08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。

#### `batch_id`｜生成批次

- **类型与可空：** string；不允许 null。**窗口：** 批次恒定。
- **定义和确定规则：** 直接取 role_profiles.batch_id；与快照所属批次相同。
- **计算来源：** role_profiles、manifest；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 每条生成角色均有值；不使用 null/0/false。
- **正常案例：** 同批角色取所属批次编号。**边界/非法案例：** 跨批同 role_id 不合并。

#### `snapshot_id`｜分析快照

- **类型与可空：** string；不允许 null。**窗口：** 快照恒定。
- **定义和确定规则：** 取经四类基础输入完整性验证的分析快照身份。
- **计算来源：** 08-02B-1 §1 快照附属元数据；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 正式快照方可生成；不使用 null/0/false。
- **正常案例：** 同一输入重复计算身份相同。**边界/非法案例：** 输入摘要不符不得发布。

#### `role_id`｜角色编号

- **类型与可空：** int64；不允许 null。**窗口：** 批次恒定。
- **定义和确定规则：** 直接取角色人口基表的 role_id。
- **计算来源：** role_profiles；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 每条生成角色均有值；不使用 null/0/false。
- **正常案例：** 未首登角色也保留。**边界/非法案例：** 不同批次同 role_id 不串联。

#### `first_login_observed_flag`｜合法首登已观察

- **类型与可空：** boolean；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 当前快照存在该角色首条合法 LoginRole 为 true，否则 false。
- **计算来源：** events(LoginRole)、session_facts.login_event_id；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 快照事件完整性校验通过；false=当前未观察到首登；null 不允许。
- **正常案例：** 首登事件已纳入→true。**边界/非法案例：** 首登未纳入→false，不造任务事实。

#### `first_login_at`｜首次合法登录时刻

- **类型与可空：** datetime；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 首条合法 LoginRole.ts；以事件时间和 event_seq 定序。
- **计算来源：** events(LoginRole)、session_facts.login_at；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 首登已观察；null=未观察到首登；0/false 不适用。
- **正常案例：** 合法首登 19:00→19:00。**边界/非法案例：** 迟到首登未纳入→null。

#### `first_login_date`｜首次登录自然日

- **类型与可空：** date；允许 null。**窗口：** D0 自然日。
- **定义和确定规则：** DATE(first_login_at)，时区 Asia/Shanghai，定义 D0。
- **计算来源：** first_login_at、07-03 §15；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 首登已观察；null=无首登；0/false 不适用。
- **正常案例：** 首登 11月2日 23:59→11月2日。**边界/非法案例：** 无首登→null。

#### `first_login_event_id`｜首登原始事件编号

- **类型与可空：** string；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 指向当前快照确认的首次合法 LoginRole.event_id。
- **计算来源：** events.event_id、session_facts.login_event_id；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 首登已观察；null=无合法首登；0/false 不适用。
- **正常案例：** 可回查首登 JSON。**边界/非法案例：** 事件 ID 冲突时不发布可信特征。

#### `task_168h_end_at`｜首登后任务窗口终点

- **类型与可空：** datetime；允许 null。**窗口：** 首登后 168 小时。
- **定义和确定规则：** first_login_at + 168 小时，窗口 [first_login_at,task_168h_end_at)。
- **计算来源：** first_login_at、07-03 §15；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 首登已观察；null=无首登；0/false 不适用。
- **正常案例：** 周一 19:00→下周一 19:00。**边界/非法案例：** 不得用 D7 自然日末代替。

#### `task_168h_eligible_flag`｜任务窗口完整观察资格

- **类型与可空：** boolean；不允许 null。**窗口：** 首登后 168 小时。
- **定义和确定规则：** 存在首登，观察截止覆盖 168 小时终点且该窗口所需接收、抽取与证据完整，才为 true。
- **计算来源：** 快照双截止、输入完整性、07-03 §15；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 窗口和接收范围完整；false=未满窗或无首登；null 不允许；接收完整性按第9章 Q(W) 校验。
- **正常案例：** 终点已覆盖且抽取完整→true。**边界/非法案例：** 截止在终点前→false。

#### `d1_eligible_flag`｜D1留存观察资格

- **类型与可空：** boolean；不允许 null。**窗口：** D1自然日。
- **定义和确定规则：** 首登 D0 后第 1 个 Asia/Shanghai 自然日完整处于观察与所需接收范围内，且合格日志抽取完整时为 true。
- **计算来源：** first_login_date、快照双截止、07-03 §15；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 对应整日与接收范围完整；false=无首登或未完整覆盖；null 不允许；接收范围按第9章 Q(W) 校验。
- **正常案例：** 覆盖该日 00:00 至次日 00:00→true。**边界/非法案例：** 截止在当日 23:59→false。

#### `d3_eligible_flag`｜D3留存观察资格

- **类型与可空：** boolean；不允许 null。**窗口：** D3自然日。
- **定义和确定规则：** 首登 D0 后第 3 个 Asia/Shanghai 自然日完整处于观察与所需接收范围内，且合格日志抽取完整时为 true。
- **计算来源：** first_login_date、快照双截止、07-03 §15；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 对应整日与接收范围完整；false=无首登或未完整覆盖；null 不允许；接收范围按第9章 Q(W) 校验。
- **正常案例：** 覆盖该日 00:00 至次日 00:00→true。**边界/非法案例：** 截止在当日 23:59→false。

#### `d7_eligible_flag`｜D7留存观察资格

- **类型与可空：** boolean；不允许 null。**窗口：** D7自然日。
- **定义和确定规则：** 首登 D0 后第 7 个 Asia/Shanghai 自然日完整处于观察与所需接收范围内，且合格日志抽取完整时为 true。
- **计算来源：** first_login_date、快照双截止、07-03 §15；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 对应整日与接收范围完整；false=无首登或未完整覆盖；null 不允许；接收范围按第9章 Q(W) 校验。
- **正常案例：** 覆盖该日 00:00 至次日 00:00→true。**边界/非法案例：** 截止在当日 23:59→false。

#### `d1_returned_flag`｜D1合法登录留存

- **类型与可空：** boolean；允许 null。**窗口：** D1自然日。
- **定义和确定规则：** 若 d1_eligible_flag=true，该自然日至少一条合法 LoginRole 则 true，否则 false。
- **计算来源：** events(LoginRole)、session_facts.login_date；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 对应 d1_eligible_flag=true；null=资格不完整；false=合格但无登录；true=合格且有登录。
- **正常案例：** 合格日登录两次→true（角色只计一次）。**边界/非法案例：** 未满整日即使暂未登录→null。

#### `d3_returned_flag`｜D3合法登录留存

- **类型与可空：** boolean；允许 null。**窗口：** D3自然日。
- **定义和确定规则：** 若 d3_eligible_flag=true，该自然日至少一条合法 LoginRole 则 true，否则 false。
- **计算来源：** events(LoginRole)、session_facts.login_date；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 对应 d3_eligible_flag=true；null=资格不完整；false=合格但无登录；true=合格且有登录。
- **正常案例：** 合格日登录两次→true（角色只计一次）。**边界/非法案例：** 未满整日即使暂未登录→null。

#### `d7_returned_flag`｜D7合法登录留存

- **类型与可空：** boolean；允许 null。**窗口：** D7自然日。
- **定义和确定规则：** 若 d7_eligible_flag=true，该自然日至少一条合法 LoginRole 则 true，否则 false。
- **计算来源：** events(LoginRole)、session_facts.login_date；正式文件入口为 [08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)、[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 对应 d7_eligible_flag=true；null=资格不完整；false=合格但无登录；true=合格且有登录。
- **正常案例：** 合格日登录两次→true（角色只计一次）。**边界/非法案例：** 未满整日即使暂未登录→null。

### 6.2 B｜主线进度：14 字段

来源入口：[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。

#### `t01_status`｜T01主线当前状态

- **类型与可空：** string；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取同批同快照 task_facts.task_id=T01 的 task_status；仅 locked/available/in_progress/completed。
- **计算来源：** task_facts.task_status；07-04-01；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 已观察合法首登并生成五项任务事实；null=无首登/无合法任务事实；不以 false 或 0 表示状态。
- **正常案例：** 合法 TaskComplete 后为 completed。**边界/非法案例：** 进度为 1.0 但完成事件缺失时仍 in_progress。

#### `t02_status`｜T02主线当前状态

- **类型与可空：** string；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取同批同快照 task_facts.task_id=T02 的 task_status；仅 locked/available/in_progress/completed。
- **计算来源：** task_facts.task_status；07-04-02；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 已观察合法首登并生成五项任务事实；null=无首登/无合法任务事实；不以 false 或 0 表示状态。
- **正常案例：** 合法 TaskComplete 后为 completed。**边界/非法案例：** 进度为 1.0 但完成事件缺失时仍 in_progress。

#### `t03_status`｜T03主线当前状态

- **类型与可空：** string；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取同批同快照 task_facts.task_id=T03 的 task_status；仅 locked/available/in_progress/completed。
- **计算来源：** task_facts.task_status；07-04-03；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 已观察合法首登并生成五项任务事实；null=无首登/无合法任务事实；不以 false 或 0 表示状态。
- **正常案例：** 合法 TaskComplete 后为 completed。**边界/非法案例：** 进度为 1.0 但完成事件缺失时仍 in_progress。

#### `t04_status`｜T04主线当前状态

- **类型与可空：** string；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取同批同快照 task_facts.task_id=T04 的 task_status；仅 locked/available/in_progress/completed。
- **计算来源：** task_facts.task_status；07-04-04；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 已观察合法首登并生成五项任务事实；null=无首登/无合法任务事实；不以 false 或 0 表示状态。
- **正常案例：** 合法 TaskComplete 后为 completed。**边界/非法案例：** 进度为 1.0 但完成事件缺失时仍 in_progress。

#### `t05_status`｜T05主线当前状态

- **类型与可空：** string；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取同批同快照 task_facts.task_id=T05 的 task_status；仅 locked/available/in_progress/completed。
- **计算来源：** task_facts.task_status；07-04-05；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 已观察合法首登并生成五项任务事实；null=无首登/无合法任务事实；不以 false 或 0 表示状态。
- **正常案例：** 合法 TaskComplete 后为 completed。**边界/非法案例：** 进度为 1.0 但完成事件缺失时仍 in_progress。

#### `t01_progress_ratio`｜T01标准化当前进度

- **类型与可空：** float64；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取同批同快照 task_facts.task_id=T01 的 progress_ratio，范围 0—1；T04/T05 由业务状态映射。
- **计算来源：** task_facts.progress_ratio；07-04-01；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 已观察合法首登且任务事实有效；null=无合法任务事实；0=已知进度零；false 不适用。
- **正常案例：** 合法进度到终点为 1.0。**边界/非法案例：** 1.0 不自动改写 task_status；168h 指标另查事件时刻。

#### `t02_progress_ratio`｜T02标准化当前进度

- **类型与可空：** float64；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取同批同快照 task_facts.task_id=T02 的 progress_ratio，范围 0—1；T04/T05 由业务状态映射。
- **计算来源：** task_facts.progress_ratio；07-04-02；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 已观察合法首登且任务事实有效；null=无合法任务事实；0=已知进度零；false 不适用。
- **正常案例：** 合法进度到终点为 1.0。**边界/非法案例：** 1.0 不自动改写 task_status；168h 指标另查事件时刻。

#### `t03_progress_ratio`｜T03标准化当前进度

- **类型与可空：** float64；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取同批同快照 task_facts.task_id=T03 的 progress_ratio，范围 0—1；T04/T05 由业务状态映射。
- **计算来源：** task_facts.progress_ratio；07-04-03；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 已观察合法首登且任务事实有效；null=无合法任务事实；0=已知进度零；false 不适用。
- **正常案例：** 合法进度到终点为 1.0。**边界/非法案例：** 1.0 不自动改写 task_status；168h 指标另查事件时刻。

#### `t04_progress_ratio`｜T04标准化当前进度

- **类型与可空：** float64；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取同批同快照 task_facts.task_id=T04 的 progress_ratio，范围 0—1；T04/T05 由业务状态映射。
- **计算来源：** task_facts.progress_ratio；07-04-04；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 已观察合法首登且任务事实有效；null=无合法任务事实；0=已知进度零；false 不适用。
- **正常案例：** 合法进度到终点为 1.0。**边界/非法案例：** 1.0 不自动改写 task_status；168h 指标另查事件时刻。

#### `t05_progress_ratio`｜T05标准化当前进度

- **类型与可空：** float64；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取同批同快照 task_facts.task_id=T05 的 progress_ratio，范围 0—1；T04/T05 由业务状态映射。
- **计算来源：** task_facts.progress_ratio；07-04-05；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 已观察合法首登且任务事实有效；null=无合法任务事实；0=已知进度零；false 不适用。
- **正常案例：** 合法进度到终点为 1.0。**边界/非法案例：** 1.0 不自动改写 task_status；168h 指标另查事件时刻。

#### `tasks_started_count`｜已开始主线任务数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT_DISTINCT(task_facts.task_id WHERE started_at 非 null)，只取 T01—T05 同快照合法事实。
- **计算来源：** task_facts.started_at/task_id；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 快照任务事实校验通过；0=无已开始任务；null 不允许。
- **正常案例：** T01、T02 已开始→2。**边界/非法案例：** 无首登→0；不造五项任务事实。

#### `tasks_completed_count`｜合法完成主线任务数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT_DISTINCT(task_id WHERE task_status=completed AND complete_event_id 合法)。
- **计算来源：** task_facts.task_status/complete_event_id；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 快照任务事实校验通过；0=无合法完成；null 不允许。
- **正常案例：** T01、T02 合法完成→2。**边界/非法案例：** T04 进度 1.0 但 TaskComplete 缺失不增加。

#### `furthest_started_task_id`｜最远已开始任务

- **类型与可空：** string；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 在 started_at 非 null 的合法任务中按 T01→T05 顺序取序号最大的 task_id。
- **计算来源：** task_facts.started_at/task_id；全局状态机；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 至少一项已合法开始；null=尚无任务开始；0/false 不适用。
- **正常案例：** 已开始 T01—T03→T03。**边界/非法案例：** 仅 T01 available→null。

#### `furthest_completed_task_id`｜最远合法完成任务

- **类型与可空：** string；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 在 task_status=completed 且 complete_event_id 合法的任务中按 T01→T05 取最远 task_id。
- **计算来源：** task_facts.task_status/complete_event_id；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-04-01](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md)。
- **观察资格与值语义：** 至少一项合法完成；null=无合法完成；0/false 不适用。
- **正常案例：** T01/T02 已完成→T02。**边界/非法案例：** T03 进度 1.0 但 TaskComplete 缺失→仍 T02。

### 6.3 C｜会话与回访：10 字段

来源入口：[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。

#### `session_count`｜合法会话数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT_DISTINCT(session_facts.session_id)；同批快照一角色，去重合法 LoginRole 建立的会话。
- **计算来源：** session_facts.session_id/login_event_id；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 合法快照；0=无合法首登会话；null 不允许。
- **正常案例：** 三次登录→3。**边界/非法案例：** 重复投递 LoginRole 不增数。

#### `login_active_day_count`｜有登录自然日数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 将 session_facts.login_at 按 Asia/Shanghai 解释后，COUNT_DISTINCT(DATE(login_at))。
- **计算来源：** session_facts.login_date；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 合法会话已观测；0=无登录；null 不允许。
- **正常案例：** 同日两次、次日一次→2。**边界/非法案例：** 不能用会话数 3。

#### `last_login_at`｜最近合法登录时刻

- **类型与可空：** datetime；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** MAX(session_facts.login_at)。
- **计算来源：** session_facts.login_at；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 至少一次合法会话；null=无登录；0/false 不适用。
- **正常案例：** 两次登录取较晚时刻。**边界/非法案例：** 孤立无 LoginRole 的事件不能充当登录。

#### `return_session_count`｜首登后合法会话数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** MAX(session_count-1,0)，按合法 LoginRole 顺序，不解析 session_id。
- **计算来源：** session_facts.session_index；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 合法会话已观测；0=仅首登或无登录；null 不允许。
- **正常案例：** 三次登录→2。**边界/非法案例：** 同日额外登录也计一次回访会话。

#### `cross_day_return_flag`｜首登后跨日再登录

- **类型与可空：** boolean；不允许 null。**窗口：** 当前快照；非 168h 指标字段。
- **定义和确定规则：** 存在合法登录自然日严格晚于 first_login_date 为 true。
- **计算来源：** session_facts.login_date、first_login_date；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 首登已观测；无首登则 false；false=当前快照未观察到跨日登录；null 不允许。
- **正常案例：** D0 后次日登录→true。**边界/非法案例：** D0 同日额外登录→false；168h 指标必须另按窗口筛选。

#### `cross_session_task_count`｜跨会话主线任务数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(task_facts.task_id WHERE sessions_touched_count>1 AND started_at 非 null)，每项任务最多一次。
- **计算来源：** task_facts.sessions_touched_count；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 任务事实与会话事实一致；0=无跨会话任务；null 不允许。
- **正常案例：** T02 生命周期跨三会话→1。**边界/非法案例：** 不能把同任务三会话计为 3。

#### `has_cross_session_task_flag`｜存在跨会话任务

- **类型与可空：** boolean；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** cross_session_task_count>0。
- **计算来源：** cross_session_task_count；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 快照任务事实有效；false=数量 0；null 不允许。
- **正常案例：** T02 跨会话→true。**边界/非法案例：** 无登录/无已开始任务→false。

#### `closed_session_count`｜已真实结束会话数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(session_facts WHERE session_status=closed 且结束证据合法)。
- **计算来源：** session_facts.session_status/session_end_event_id；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 合法会话事实；0=未见真实结束；null 不允许。
- **正常案例：** 两次合法 SessionEnd→2。**边界/非法案例：** end_unobserved 不计入。

#### `end_unobserved_session_count`｜未观测结束会话数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(session_facts WHERE session_status=end_unobserved)。
- **计算来源：** session_facts.session_status；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 合法会话事实；0=无该状态；null 不允许。
- **正常案例：** 一会话缺结束事件→1。**边界/非法案例：** 不得由观察截止伪造 SessionEnd。

#### `closed_session_seconds_sum`｜已关闭会话已知时长合计

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** SUM(仅 closed 且 session_duration_seconds 合法的完整会话秒数)，空集合为 0。
- **计算来源：** session_facts.session_duration_seconds/status；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-03](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)。
- **观察资格与值语义：** 合法关闭会话计时证据完整；0=无已关闭会话；null 不允许；不代表完整在线时长。
- **正常案例：** 30 分钟与 20 分钟→3000 秒。**边界/非法案例：** 未结束会话不以截止补时。

### 6.4 D｜操作与耗时：8 字段

来源入口：[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)。

#### `t01_elapsed_seconds`｜T01完整任务自然经过秒数

- **类型与可空：** integer；允许 null。**窗口：** 当前快照完成事实。
- **定义和确定规则：** 取 task_facts.task_id=T01 的 elapsed_seconds，仅合法 TaskStart 至合法 TaskComplete 完整时间，包含离线和活动等待。
- **计算来源：** task_facts.elapsed_seconds/start_event_id/complete_event_id；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)。
- **观察资格与值语义：** 任务已合法完成；null=未完成或无首登；0 仅表示同秒合法完成；false 不适用。
- **正常案例：** 合法 600 秒完成→600。**边界/非法案例：** 未完成只有 elapsed_until_snapshot_seconds 时仍 null。

#### `t02_elapsed_seconds`｜T02完整任务自然经过秒数

- **类型与可空：** integer；允许 null。**窗口：** 当前快照完成事实。
- **定义和确定规则：** 取 task_facts.task_id=T02 的 elapsed_seconds，仅合法 TaskStart 至合法 TaskComplete 完整时间，包含离线和活动等待。
- **计算来源：** task_facts.elapsed_seconds/start_event_id/complete_event_id；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)。
- **观察资格与值语义：** 任务已合法完成；null=未完成或无首登；0 仅表示同秒合法完成；false 不适用。
- **正常案例：** 合法 600 秒完成→600。**边界/非法案例：** 未完成只有 elapsed_until_snapshot_seconds 时仍 null。

#### `t03_elapsed_seconds`｜T03完整任务自然经过秒数

- **类型与可空：** integer；允许 null。**窗口：** 当前快照完成事实。
- **定义和确定规则：** 取 task_facts.task_id=T03 的 elapsed_seconds，仅合法 TaskStart 至合法 TaskComplete 完整时间，包含离线和活动等待。
- **计算来源：** task_facts.elapsed_seconds/start_event_id/complete_event_id；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)。
- **观察资格与值语义：** 任务已合法完成；null=未完成或无首登；0 仅表示同秒合法完成；false 不适用。
- **正常案例：** 合法 600 秒完成→600。**边界/非法案例：** 未完成只有 elapsed_until_snapshot_seconds 时仍 null。

#### `t04_elapsed_seconds`｜T04完整任务自然经过秒数

- **类型与可空：** integer；允许 null。**窗口：** 当前快照完成事实。
- **定义和确定规则：** 取 task_facts.task_id=T04 的 elapsed_seconds，仅合法 TaskStart 至合法 TaskComplete 完整时间，包含离线和活动等待。
- **计算来源：** task_facts.elapsed_seconds/start_event_id/complete_event_id；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)。
- **观察资格与值语义：** 任务已合法完成；null=未完成或无首登；0 仅表示同秒合法完成；false 不适用。
- **正常案例：** 合法 600 秒完成→600。**边界/非法案例：** 未完成只有 elapsed_until_snapshot_seconds 时仍 null。

#### `t05_elapsed_seconds`｜T05完整任务自然经过秒数

- **类型与可空：** integer；允许 null。**窗口：** 当前快照完成事实。
- **定义和确定规则：** 取 task_facts.task_id=T05 的 elapsed_seconds，仅合法 TaskStart 至合法 TaskComplete 完整时间，包含离线和活动等待。
- **计算来源：** task_facts.elapsed_seconds/start_event_id/complete_event_id；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)。
- **观察资格与值语义：** 任务已合法完成；null=未完成或无首登；0 仅表示同秒合法完成；false 不适用。
- **正常案例：** 合法 600 秒完成→600。**边界/非法案例：** 未完成只有 elapsed_until_snapshot_seconds 时仍 null。

#### `total_task_active_seconds`｜五任务唯一有效操作秒数

- **类型与可空：** integer；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 对 T01—T05 的 task_active_seconds 按实际操作片段去重后求和；任一已发生任务必要计时缺证据则完整总量为 null。
- **计算来源：** task_facts.task_active_seconds；07-05 §一；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)。
- **观察资格与值语义：** 操作来源与任务归属可核验；0=无任务有效操作；null=已发生操作但完整秒数未知。
- **正常案例：** T01 60 秒、T02 40 秒→100。**边界/非法案例：** 钓鱼尝试和同秒 TaskProgress 不重复；缺 1 段计时→null。

#### `total_task_wait_seconds`｜五任务主动等待秒数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** SUM(T01—T05 合法 task_facts.task_wait_seconds)，仅实际 wait_segment；自然经过不倒推等待。
- **计算来源：** task_facts.task_wait_seconds、wait_segment；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)。
- **观察资格与值语义：** 合法等待证据齐全；异常输入进入质量失败；0=无实际等待；null 不作为正式结果。
- **正常案例：** T04 合法等待 600 秒→600。**边界/非法案例：** 离线经过 600 秒且无 wait_segment→0。

#### `total_completed_task_elapsed_seconds`｜已完成任务完整经过秒数合计

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** SUM(task_facts.elapsed_seconds WHERE task_status=completed AND complete_event_id 合法)；空集合为 0。
- **计算来源：** task_facts.elapsed_seconds/status/complete_event_id；正式文件入口为 [08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)、[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)。
- **观察资格与值语义：** 仅合法完成任务；0=无已完成任务；不代表全部五任务总耗时。
- **正常案例：** T01 100 秒、T02 200 秒→300。**边界/非法案例：** 未完成 T03 的快照截至经过时间不并入。

### 6.5 E｜钓鱼行为：9 字段

来源入口：[08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。

#### `tutorial_fishing_attempt_count`｜教学钓鱼尝试次数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(fishing_attempt_facts WHERE activity_context=task AND task_id=T03)，成功失败均计。
- **计算来源：** fishing_attempt_facts.event_id/context/task_id；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。
- **观察资格与值语义：** 合法尝试事实；0=尚无实际教学尝试；null 不允许。
- **正常案例：** 一次失败一次成功→2。**边界/非法案例：** 候选动作未执行→0。

#### `tutorial_fishing_failure_count`｜教学钓鱼失败次数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(合法教学尝试 WHERE outcome=failed)。
- **计算来源：** fishing_attempt_facts.outcome；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。
- **观察资格与值语义：** 合法教学尝试；0=未尝试或全部成功；null 不允许。
- **正常案例：** 两次失败→2。**边界/非法案例：** 自主失败不计。

#### `tutorial_fishing_first_success_at`｜首次教学成功钓获时间

- **类型与可空：** datetime；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** MIN(attempted_at WHERE 教学尝试 is_success=true)。
- **计算来源：** fishing_attempt_facts.attempted_at/is_success；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。
- **观察资格与值语义：** 至少一次合法教学成功；null=尚未教学成功；0/false 不适用。
- **正常案例：** 第三次教学尝试成功取该时刻。**边界/非法案例：** 自由钓鱼成功不代替。

#### `tutorial_fishing_attempts_to_first_success`｜首次教学成功所需尝试数

- **类型与可空：** integer；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 按合法教学尝试事件顺序，从第一尝试累计至首次成功并含成功尝试。
- **计算来源：** fishing_attempt_facts.attempt_index_context/is_success；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。
- **观察资格与值语义：** 存在首次教学成功；null=尚未成功；0 不代表首次成功。
- **正常案例：** 两败一成→3。**边界/非法案例：** 只有失败→null。

#### `tutorial_return_completed_flag`｜教学回接已完成

- **类型与可空：** boolean；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** T03 合法 fishing_step 已达到 2 或 3，表示回接节点已完成；不以自由钓鱼推进。
- **计算来源：** task_facts.progress_value/key；T03 TaskProgress；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。
- **观察资格与值语义：** T03 任务事实可验证；null=无首登/证据不足；false=已知未回接。
- **正常案例：** fishing_step=2→true。**边界/非法案例：** 钓获成功但尚未回接、step=1→false。

#### `tutorial_delivery_completed_flag`｜教学交付已完成

- **类型与可空：** boolean；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** T03 合法 fishing_step=3 表示交付节点完成；与正式 TaskComplete 状态分开。
- **计算来源：** task_facts.progress_value/key；T03 TaskProgress；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。
- **观察资格与值语义：** T03 任务事实可验证；null=无首登/证据不足；false=已知未交付。
- **正常案例：** step=3→true。**边界/非法案例：** step=2→false；TaskComplete 迟到不伪造。

#### `free_fishing_attempt_count`｜自主钓鱼尝试次数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(fishing_attempt_facts WHERE activity_context=free AND task_id IS NULL)，已登记启用且具资格。
- **计算来源：** fishing_attempt_facts.activity_context/task_id；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。
- **观察资格与值语义：** 首次教学成功后自主钓鱼合法；0=无实际自主尝试；null 不允许。
- **正常案例：** 自由钓鱼 2 次→2。**边界/非法案例：** 教学尝试不计。

#### `free_fishing_success_count`｜自主钓鱼成功次数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(合法自由钓鱼尝试 WHERE is_success=true)。
- **计算来源：** fishing_attempt_facts.is_success/context；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。
- **观察资格与值语义：** 合法自主尝试；0=无成功；null 不允许。
- **正常案例：** 两次自主尝试一成→1。**边界/非法案例：** 教学成功不计。

#### `fishing_active_seconds_sum`｜实际钓鱼操作秒数合计

- **类型与可空：** integer；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** SUM(合法教学与自主 fishing_attempt_facts.active_seconds)；任一已发生尝试缺必要时间证据时完整总量为 null。
- **计算来源：** fishing_attempt_facts.active_seconds；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。
- **观察资格与值语义：** 每次纳入尝试有合法计时；0=无尝试；null=有尝试但时间缺失。
- **正常案例：** 30 秒加 40 秒→70。**边界/非法案例：** 成功尝试同秒 TaskProgress 不重复计时。

### 6.6 F｜派对行为：9 字段

来源入口：[08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。

#### `party_registration_count`｜成功报名次数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(party_registration_facts.registration_event_id)；一条合法成功报名一事实。
- **计算来源：** party_registration_facts.registration_event_id；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **观察资格与值语义：** 报名事实可核验；0=无成功报名；null 不允许。
- **正常案例：** 两场分别报名→2。**边界/非法案例：** 仅 D02 候选报名不计。

#### `party_entry_count`｜正式派对入场次数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(party_session_facts 的合法参与键)，只计成功关联报名的 PartyMatchStart。
- **计算来源：** party_session_facts.start_event_id/party_instance_id；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **观察资格与值语义：** 合法报名与对局映射完整；0=无正式参与；null 不允许。
- **正常案例：** 一次入场→1。**边界/非法案例：** F02 孤立先到入场不计。

#### `party_missed_count`｜已确认错过报名次数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(party_registration_facts WHERE registration_status=missed AND missed_flag=true)，按 F01 快照资格。
- **计算来源：** party_registration_facts.registration_status/missed_flag；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **观察资格与值语义：** 双截止、抽取和关联资格已满足；0=当前无已确认错过；待判定报名不强判 missed。
- **正常案例：** 合格缺席一场→1。**边界/非法案例：** 刚到开场或有待关联入场→不增数。

#### `party_early_leave_count`｜提前离场参与次数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(合法 party_session_facts WHERE end_reason=left AND early_leave_flag=true)。
- **计算来源：** party_session_facts.end_reason/early_leave_flag；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **观察资格与值语义：** 实际结束证据完整；0=无已确认提前离场；null 不允许。
- **正常案例：** 一次 left→1。**边界/非法案例：** 未见 PartyMatchEnd 不算 left。

#### `party_normal_completion_count`｜正常结算参与次数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(合法 party_session_facts WHERE end_reason=completed AND normal_completion_flag=true)。
- **计算来源：** party_session_facts.end_reason/normal_completion_flag；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **观察资格与值语义：** 实际结束证据完整；0=无已确认正常结算；null 不允许。
- **正常案例：** 一次 completed→1。**边界/非法案例：** 成功报名本身不算结算。

#### `party_registered_pending_count`｜尚待入场/缺席判定报名数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** COUNT(party_registration_facts WHERE registration_status=registered)，保留待判定记录。
- **计算来源：** party_registration_facts.registration_status；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **观察资格与值语义：** 当前快照报名事实合法；0=无待判定报名；null 不允许。
- **正常案例：** 已报名未开场→1。**边界/非法案例：** F01 资格不足不得移到 missed。

#### `party_active_wait_seconds`｜实际派对主动等待秒数

- **类型与可空：** integer；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** SUM(合法 party_registration_facts.active_wait_seconds)，只取实际 wait_segment。
- **计算来源：** party_registration_facts.active_wait_seconds；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **观察资格与值语义：** 报名等待证据可验证；0=没有实际等待；null 不允许。
- **正常案例：** 报名后实际等 600 秒→600。**边界/非法案例：** 报名至开场经过 600 秒但未主动等待→0。

#### `party_participation_seconds_total`｜完整派对参与秒数合计

- **类型与可空：** integer；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** SUM(合法且结束已观察的 party_session_facts.participation_seconds)；若纳入参与尚未结束，完整总时长不能确认，已确认约定为 null〔C02-L01，已审核规则保留〕。
- **计算来源：** party_session_facts.participation_seconds/end_event_id；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **观察资格与值语义：** 全部纳入参与具有完整结束证据才可作为完整总时长；0=无参与；null=有未完结参与或必要时间缺失。
- **正常案例：** 两局各 900 秒→1800。**边界/非法案例：** 一局进行中不得用观察截止补全。

#### `first_party_entry_at`｜首次正式派对入场时刻

- **类型与可空：** datetime；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** MIN(合法 party_session_facts.started_at)。
- **计算来源：** party_session_facts.started_at/start_event_id；正式文件入口为 [08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)、[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **观察资格与值语义：** 至少一条正式参与事实；null=无合法入场；0/false 不适用。
- **正常案例：** 两次入场取较早。**边界/非法案例：** F02 孤立入场不成为首次正式入场。

### 6.7 G｜农场与加速：10 字段

来源入口：[08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)、[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。

#### `tutorial_crop_planted_flag`｜教学小麦已实际播种

- **类型与可空：** boolean；不允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 存在合法 activity_context=task、task_id=T05、crop_id=wheat 的 crop_cycle_facts。
- **计算来源：** crop_cycle_facts.plant_event_id/context/task_id/crop_id；正式文件入口为 [08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)、[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。
- **观察资格与值语义：** 快照作物事实与任务资格合法；false=无合法教学播种；null 不允许。
- **正常案例：** 合法 PlantResult→true。**边界/非法案例：** 计划播种但无 PlantResult→false。

#### `tutorial_crop_matured_flag`｜教学小麦已实际成熟

- **类型与可空：** boolean；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 合法教学轮次 crop_status_asof 为 ready 或 harvested 时 true；growing 时 false。
- **计算来源：** crop_cycle_facts.crop_status_asof/effective_mature_at；正式文件入口为 [08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)、[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。
- **观察资格与值语义：** 有合法教学播种事实；null=无教学轮次或关键证据不足；false=已播种但仍生长。
- **正常案例：** 自然成熟已过→true。**边界/非法案例：** 自然成熟恰等观察截止→false。

#### `tutorial_crop_harvested_flag`｜教学小麦已实际收割

- **类型与可空：** boolean；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 合法教学轮次 crop_status_asof=harvested 且 harvest_event_id 合法时 true。
- **计算来源：** crop_cycle_facts.crop_status_asof/harvest_event_id；正式文件入口为 [08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)、[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。
- **观察资格与值语义：** 有合法教学轮次；null=无教学轮次或关键证据不足；false=已播种未收割。
- **正常案例：** 合法 HarvestResult→true。**边界/非法案例：** ready 但未收割→false，T05 未完成。

#### `tutorial_crop_boost_used_flag`｜教学小麦已成功加速

- **类型与可空：** boolean；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取合法教学轮次 boost_used；必须有成功 use_acceleration 原始事件。
- **计算来源：** crop_cycle_facts.boost_used/boost_event_id；正式文件入口为 [08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)、[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。
- **观察资格与值语义：** 有合法教学轮次；null=无轮次或证据不足；false=有轮次但未观察合法成功加速。
- **正常案例：** 合法加速事件→true。**边界/非法案例：** 播种后 300 秒提示开放但无事件→false。

#### `tutorial_crop_maturity_mode`｜教学小麦实际成熟方式

- **类型与可空：** string；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取 crop_cycle_facts.maturity_mode；实际成熟后仅 natural/boosted。
- **计算来源：** crop_cycle_facts.maturity_mode；正式文件入口为 [08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)、[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。
- **观察资格与值语义：** 有合法且已成熟教学轮次；null=无轮次或尚在 growing；0/false 不适用。
- **正常案例：** 合法自然成熟→natural。**边界/非法案例：** 仅 future natural_mature_at 不提前写 natural。

#### `tutorial_crop_cross_day_maturity_flag`｜教学小麦跨日成熟

- **类型与可空：** boolean；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取 crop_cycle_facts.cross_day_maturity_flag，比较北京时间播种日与实际成熟日。
- **计算来源：** crop_cycle_facts.cross_day_maturity_flag；正式文件入口为 [08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)、[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。
- **观察资格与值语义：** 已实际成熟；null=未成熟或无轮次；false=成熟但同自然日。
- **正常案例：** 次日自然成熟→true。**边界/非法案例：** 未来预计次日成熟但尚 growing→null。

#### `tutorial_crop_matured_while_offline_flag`｜教学小麦离线成熟

- **类型与可空：** boolean；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取 crop_cycle_facts.matured_while_offline_flag，以成熟同秒登录前合法会话状态判断。
- **计算来源：** crop_cycle_facts.matured_while_offline_flag；正式文件入口为 [08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)、[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。
- **观察资格与值语义：** 已成熟且会话证据可判定；null=未成熟/会话证据不足；false=可确认在线。
- **正常案例：** 离线成熟与同秒新登录→true。**边界/非法案例：** 缺 SessionEnd 不自动推断在线或离线。

#### `tutorial_crop_first_return_flag`｜成熟后收割前有新登录

- **类型与可空：** boolean；允许 null。**窗口：** 当前快照；不等于 24h 指标。
- **定义和确定规则：** 实际成熟后、合法收割前存在 crop_cycle_facts.first_login_after_maturity_at 为 true；无合格新登录为 false。
- **计算来源：** crop_cycle_facts.first_login_after_maturity_at；正式文件入口为 [08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)、[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。
- **观察资格与值语义：** 已实际成熟；同秒依 F03；null=未成熟或关键证据不足；false=当前快照未见合格回访。
- **正常案例：** 成熟同秒合法 LoginRole→true。**边界/非法案例：** 成熟时已经在线不自动形成新登录；收割后登录不计。

#### `tutorial_crop_maturity_to_first_return_seconds`｜成熟至首次合格回访秒数

- **类型与可空：** integer；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取 crop_cycle_facts.maturity_to_first_return_seconds=first_login_after_maturity_at-effective_mature_at。
- **计算来源：** crop_cycle_facts.maturity_to_first_return_seconds；正式文件入口为 [08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)、[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。
- **观察资格与值语义：** 存在成熟后、收割前合格新登录；null=无合格回访/未成熟；0=自然成熟同秒新登录。
- **正常案例：** 成熟同秒合法登录→0。**边界/非法案例：** 收割后再次登录仍 null。

#### `tutorial_crop_mature_to_harvest_seconds`｜成熟至合法收割秒数

- **类型与可空：** integer；允许 null。**窗口：** 当前快照。
- **定义和确定规则：** 取 crop_cycle_facts.mature_to_harvest_seconds，须有合法实际 HarvestResult。
- **计算来源：** crop_cycle_facts.mature_to_harvest_seconds/harvest_event_id；正式文件入口为 [08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)、[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。
- **观察资格与值语义：** 已合法成熟并成功收割；null=未收割或证据不足；0=同秒合法收割且操作起点合格。
- **正常案例：** 成熟后 3600 秒收割→3600。**边界/非法案例：** ready 但无 HarvestResult→null。

## 第 7 章：L4 metric_results 字典（正式实施契约）

**本次确认**31 个字段与结果粒度：同一批次、快照、指标版本、窗口、筛选及分群条件下的一条结果。以下类型与可空性是正式实施契约〔C02-M01/C02-L01〕，具体编码与存储按本章 7.32—7.38 执行建议。逻辑结果身份为 (batch_id,snapshot_id,metric_id,metric_version,window_id,filter_signature,group_by_signature,group_key_json)。筛选与分组 JSON 必须稳定规范化，规范化算法版本为 CJ02-1。

### `batch_id`

- **类型/可空：** string；非空。**定义：**结果所属生成批次；不得跨批混合成员。
- **来源与默认/适用行为：**manifest.batch_id；从上游批次复制，无默认猜测值。
- **正常案例：**baseline_001。**异常/边界：**与 snapshot 批次不符→拒绝。

### `snapshot_id`

- **类型/可空：** string；非空。**定义：**经验证的分析快照身份。
- **来源与默认/适用行为：**快照附属元数据；同一稳定输入复现；不以 computed_at 决定身份。
- **正常案例：**snap-…。**异常/边界：**基础输入摘要失败→不发布。

### `metric_id`

- **类型/可空：** string；非空。**定义：**55 项目录中的一个独立指标 ID。
- **来源与默认/适用行为：**本次确认的指标目录；必须在版本化指标定义中存在。
- **正常案例：**t01_start_rate_168h。**异常/边界：**未知 ID→拒绝。

### `metric_version`

- **类型/可空：** string；非空。**定义：**该 metric_id 的正式计算定义版本。
- **来源与默认/适用行为：**指标定义文件；不由代码自动猜测版本。
- **正常案例：**V1.0（示意）。**异常/边界：**版本与实际定义不符→拒绝。

### `window_id`
- **类型/可空：** string；非空。
- **定义：**仅取 snapshot_asof、task_168h、cohort_d1、cohort_d3、cohort_d7、maturity_24h；每个指标唯一正式值见第8章，组合资格写入定义而不增加第二个 window_id。
- **校验：**窗口值、实际边界、资格与成员行中的 window 一致；未知窗口拒绝。

### `filter_signature`
- **类型/可空：** string；非空，64位小写十六进制。
- **公式：**SHA256(UTF8(CJ02-1({canonicalization_version:"CJ02-1",filter:规范化filter_json})))。
- **校验：**从 filter_json 重算一致；只消除本章明确定义的表示差异，不猜测任意谓词语义等价。

### `filter_json`
- **类型/可空：** object；非空。无附加筛选为 {}。
- **定义：**按7.33最小谓词语法表达全量附加筛选；指标自身资格由定义文件记录。
- **校验：**任何未登记字段/操作符拒绝；原请求遗漏不得默认为无筛选；分子分母及成员回查使用同一规范化对象。

### `group_by_signature`
- **类型/可空：** string；非空，64位小写十六进制。
- **公式：**维度名称去重按Unicode标量排序，SHA256(UTF8(CJ02-1({canonicalization_version:"CJ02-1",group_by:维度数组})))；无分组为[]。
- **追溯：**完整维度数组保存在结果技术描述文件，哈希必须可重算。

### `group_key_json`
- **类型/可空：** object；非空。
- **定义：**键集合恰为已登记分组维度，值使用其原始逻辑类型；无分组为 {}。键序按 CJ02-1 规范化，null 分组值显式保留，字符串 "null" 不等于 null。
- **校验：**同义输入键顺序不改变结果身份，不允许缺键或额外键。

### `metric_value`
- **类型/可空：** finite number；允许 null。
- **分类：**合法 count 的空集合返回整数0且 value_status=ok；比例零分母返回null且 zero_denominator；mean/quantile 无有效样本返回null且 no_valid_sample。质量阻断不得发布。
- **单位：**比例为0—1，计数为整数，均值和Type7秒数可以有小数；不以统一“空集合=null”处理所有指标。

### `value_unit`

- **类型/可空：** string；非空。**定义：**明确 count、ratio、seconds 等结果单位。
- **来源与默认/适用行为：**指标定义；与指标类型一致，不由页面猜测。
- **正常案例：**ratio。**异常/边界：**0.8 误标 80%→拒绝。

### `value_status`
- **类型/可空：** string；非空。
- **正式枚举：**ok、zero_denominator、no_valid_sample；诊断中可用 blocked_quality，但该状态禁止正式发布。合法空count为ok和0。
- **校验：**状态必须与指标类型、样本数和数值关系一致；这套编码属于C02-M01，不声称来自第七轮。

### `numerator_value`

- **类型/可空：** number；允许 null。**定义：**比例指标的分子实体数量；非比例指标依定义可为 null。
- **来源与默认/适用行为：**成员集合/事实；比例必须有值并与 numerator_members_ref 一致。
- **正常案例：**4 名成功角色→4。**异常/边界：**把 4 次尝试误写为 4 名角色→拒绝。

### `denominator_value`

- **类型/可空：** number；允许 null。**定义：**比例指标的合格分母实体数量；非比例按定义可为 null。
- **来源与默认/适用行为：**观察资格与分母成员；比例必有值，0 时 metric_value=null。
- **正常案例：**5 名合格角色→5。**异常/边界：**观察不足者不得混入。

### `eligible_entity_count`

- **类型/可空：** integer；非空。**定义：**当前指标窗口满足前置资格的实体数。
- **来源与默认/适用行为：**资格筛选后的成员集合；与指标定义的实体粒度一致；不等同所有生成角色。
- **正常案例：**5 个合格任务角色→5。**异常/边界：**多次报名不能按角色去重。

### `excluded_incomplete_count`

- **类型/可空：** integer；非空。**定义：**因观察或证据不完整而排除的相应实体数。
- **来源与默认/适用行为：**资格与质量记录；0 表示确无排除；不把排除者计为未转化。
- **正常案例：**2 个未满 24h 轮次→2。**异常/边界：**同一实体重复排除不可重复计数。

### `sample_count`
- **类型/可空：** integer；非空且>=0。
- **定义：**count/mean/quantile 为实际样本成员行数；ratio 为合格分母成员行数，与 denominator_value 一致；不重复保存第三套比例样本文件。
- **边界：**空集合为0，metric_value 按类型处理。

### `numerator_entity_grain`

- **类型/可空：** string；允许 null。**定义：**分子成员的正式身份粒度。
- **来源与默认/适用行为：**指标定义；比例必填；非比例不适用可 null。
- **正常案例：**role_id。**异常/边界：**尝试级指标写 role_id→拒绝。

### `denominator_entity_grain`

- **类型/可空：** string；允许 null。**定义：**分母成员的正式身份粒度。
- **来源与默认/适用行为：**指标定义；比例必填；非比例不适用可 null。
- **正常案例：**registration_event_id。**异常/边界：**报名次数被压成角色人数→拒绝。

### `numerator_members_ref`
- **类型/可空：** string；允许 null。
- **定义：**7.35 的项目根目录相对 JSONL 路径加 #sha256=<64位小写摘要>。ratio 必填；非比例为 null。适用集合为空仍生成零字节成员文件并引用，不能以 null 代替空集合。
- **校验：**文件哈希、成员键、行数、筛选和窗口全部匹配；失败阻止发布。

### `denominator_members_ref`
- **类型/可空：** string；允许 null。
- **定义：**7.35 的项目根目录相对 JSONL 路径加 #sha256=<64位小写摘要>。ratio 必填；非比例为 null。适用集合为空仍生成零字节成员文件并引用，不能以 null 代替空集合。
- **校验：**文件哈希、成员键、行数、筛选和窗口全部匹配；失败阻止发布。

### `sample_members_ref`
- **类型/可空：** string；允许 null。
- **定义：**7.35 的项目根目录相对 JSONL 路径加 #sha256=<64位小写摘要>。count/mean/quantile 必填；ratio 为 null。适用集合为空仍生成零字节成员文件并引用，不能以 null 代替空集合。
- **校验：**文件哈希、成员键、行数、筛选和窗口全部匹配；失败阻止发布。

### `metric_definition_ref`
- **类型/可空：** string；非空。
- **定义：**analysis/metric_definitions/<metric_id>/<metric_version>/definition-<Hdef>.json#sha256=<Hdef>。
- **校验：**同一(metric_id,metric_version)只能绑定一个规范化内容摘要；公式或资格改变必须新版本。

### `derivation_version`

- **类型/可空：** string；非空。**定义：**事实与指标派生规则的实际版本。
- **来源与默认/适用行为：**分析快照附属元数据.derivation_version；与所属快照一致，不另造版本。
- **正常案例：**snapshot 指向 derivation V2→结果 V2。**异常/边界：**结果 V1 与快照 V2 不一致→拒绝。

### `computed_at`

- **类型/可空：** datetime；非空。**定义：**本条指标结果实际计算完成时间。
- **来源与默认/适用行为：**指标运行记录；仅审计时间，不参与 snapshot_id 的稳定计算。
- **正常案例：**重跑可有不同计算时间。**异常/边界：**相同 snapshot 结果因 computed_at 不同而变身份→错误。

### `spec_versions`

- **类型/可空：** object；非空。**定义：**本批实际生效的正式规格版本集合。
- **来源与默认/适用行为：**manifest.spec_versions；原样继承上游，不以正文旧引用覆盖。
- **正常案例：**包含 07-02 V1.4。**异常/边界：**只填部分且遗漏真实依赖→质量失败。

### `batch_config_version`

- **类型/可空：** string；非空。**定义：**实际生效的批次配置版本。
- **来源与默认/适用行为：**manifest.batch_config_version；与规范化配置摘要及批次一致。
- **正常案例：**Baseline 配置 V1。**异常/边界：**同批结果自行写 Variant 版本→拒绝。

### `experiment_version`

- **类型/可空：** string；非空。**定义：**本批 Baseline/Variant 实验版本。
- **来源与默认/适用行为：**manifest.experiment_version；与批次元数据一致。
- **正常案例：**Baseline 版本。**异常/边界：**跨批实验被合并→拒绝。

### `random_implementation_version`

- **类型/可空：** string；非空。**定义：**随机引擎与抽样实现版本。
- **来源与默认/适用行为：**manifest.random_implementation_version；与实际生成批次一致。
- **正常案例：**随机实现 V1。**异常/边界：**不匹配 manifest→拒绝。

### `observation_cutoff_at`

- **类型/可空：** datetime；非空。**定义：**本快照实际行为观察截止，左闭右开。
- **来源与默认/适用行为：**快照附属元数据.observation_cutoff_at；事件须满足 ts<截止；不从 manifest 初始值盲抄。
- **正常案例：**11月9日 00:00 截止。**异常/边界：**恰等截止的事件纳入→错误。

### `processing_cutoff_at`

- **类型/可空：** datetime；非空。**定义：**本快照接收处理截止，左闭右开。
- **来源与默认/适用行为：**快照附属元数据.processing_cutoff_at；事件须满足 ingested_at<截止；迟到补算可改截止生新快照。
- **正常案例：**11月10日 00:00 截止。**异常/边界：**把未来不会有迟到事件当保证→错误。

### 7.32 最小规范化编码〔C02-M01，已审核规则保留〕

算法版本为 CJ02-1，所有哈希均 SHA-256 小写64位十六进制。输入为保留类型的 JSON，不允许 NaN、无穷、重复对象键或不成对代理字符。UTF-8 无 BOM；对象键按 Unicode 标量值字典序排序；字符串保持原始 Unicode 标量，不做大小写或空白合并；双引号/反斜线转义，控制字符用小写四位 \u 编码，其余直接 UTF-8。普通数组保留业务顺序，只有明确“集合”的 in 值、group_by、事件ID列表按规范化值排序去重。

整数为无前导0的十进制；有限小数用精确十进制展开指数、去无意义尾0，-0归0；不得用二进制浮点往返改变 int64 标识或原值。数值1与1.0归一，字符串"1"不归一。时间按 Asia/Shanghai 的 YYYY-MM-DD HH:mm:ss，日期为 YYYY-MM-DD。JSON无缩进、无多余空格、无末尾换行；JSONL每行该编码并以LF结束，空集合文件为零字节。规范化版本列入定义文件与任务技术元数据，不增加31字段。

### 7.33 筛选与分组语法

filter_json 是“完全限定字段名 → 操作对象”的映射；各字段、各操作之间均为 AND。允许 eq、in、gte、gt、lte、lt、is_null；禁止对同字段混用 eq 与范围，拒绝无法解释的组合。in 数组按类型敏感 CJ02-1 编码排序去重。可筛选 role_profiles 的正式字段、role_features.first_login_date；需要按实际行为分群时可明确使用 role_features.has_cross_session_task_flag、role_features.free_fishing_attempt_count，但其语义固定为 snapshot_asof，不能冒充168h行为。其他行为窗口筛选须写入对应指标定义并升版，不随意开放任意表达式。

首版分组允许 role_profiles.persona_id、role_profiles.availability_profile_id、role_features.first_login_date、role_features.has_cross_session_task_flag。group_by 去重排序；group_key_json 键集合与其一致。原始 role_id 用于成员下钻，不以名字替代身份。批次、快照、指标资格和窗口固定为计算上下文，不可被 filter_json 覆盖。无首登角色在首登日期分群下保留 null 组；若筛选排除 null 则明确记录。

filter_signature 的哈希输入为 {"canonicalization_version":"CJ02-1","filter":filter_json}；group_by_signature 为 {"canonicalization_version":"CJ02-1","group_by":[完全限定维度名]}，均经CJ02-1编码。

### 7.34 指标定义与结果身份

定义文件完整包含 metric_id、metric_version、window_id、窗口锚点/边界、组合资格、实体键、筛选/分组许可、分子分母或样本公式、null规则、时间证据、来源规格及CJ02-1版本。Hdef=SHA256(定义文件的CJ02-1字节)。本次正式指标定义版本为 V1.0；逐项规范化定义、内容SHA-256和登记规则见第13章。本次授权登记不改变任何指标公式。同一(metric_id,metric_version)在不可变定义登记记录中只能对应一个Hdef；重跑遇不同哈希拒绝。

结果逻辑键仍为31字段中的八项：(batch_id,snapshot_id,metric_id,metric_version,window_id,filter_signature,group_by_signature,group_key_json)。Hresult 对含这八项、canonicalization_version及definition_sha256的规范化对象求SHA-256。computed_at不参与身份，重复计算的数值、成员及引用必须相同；计算时间可以不同；重复发布复用已有行并保留原computed_at，新一次运行时间记录在任务审计中，不覆盖旧行。不同快照通过snapshot_id分隔。

### 7.35 成员文件及引用

成员路径：
analysis/metric_members/b-<SHA256(batch_id的UTF8)>/s-<SHA256(snapshot_id的UTF8)>/<metric_id>/d-<Hdef>/r-<Hresult>/<set_kind>-<Hmembers>.jsonl

set_kind 为 numerator、denominator 或 sample；Hmembers 为完整JSONL原始字节摘要，包含行尾LF。结果字段的引用格式为“该项目根目录相对路径#sha256=Hmembers”。路径使用/分隔，不允许绝对路径、..或符号链接逃出项目根；文件名和引用摘要必须相同。实际成员文件在后续实现时生成，本轮仅写契约。

成员JSONL每行结构（技术产物，不是新增业务对象或事实字段）：

```json
{
  "batch_id": "baseline_001",
  "snapshot_id": "snap-<合法快照摘要>",
  "metric_id": "generated_role_count",
  "metric_version": "V1.0",
  "window_id": "snapshot_asof",
  "set_kind": "sample",
  "entity_grain": "role",
  "entity_key": {"role_id": 1000000001},
  "window": {"start_at": null, "end_at": "2026-11-10 00:00:00"},
  "sample_value": null,
  "evidence": {
    "facts": [],
    "event_ids": [],
    "event_evidence_status": "no_behavior_event",
    "input_refs": [{"object":"role_profiles","key":{"batch_id":"baseline_001","role_id":1000000001}}]
  }
}
```

此示例是无行为人口成员，原始事件数组为空合法；不造event_id。行为成员的facts记录真实对象名及主键，event_ids只放已存在且通过双截止/业务验证的事件；状态用observed，缺事件的行为资格不得用no_behavior_event绕过。sample_value只在mean/quantile保存本行实际数值，count/ratio为null。window写本行实际时间范围；task_168h和maturity_24h按成员锚点展开。输入引用回连批次完整性清单、manifest及实际场景规则版本。

| entity_grain | entity_key字段及排序 | 用途 |
|---|---|---|
| role | role_id 数值升序 | 人口、留存、漏斗、角色率 |
| role_task | role_id数值、task_id字符串 | 任务耗时样本 |
| fishing_attempt | event_id字符串 | 钓鱼尝试 |
| party_registration | registration_event_id字符串 | 报名次数 |
| party_session | role_id数值、party_instance_id字符串 | 派对参与 |
| crop_cycle | role_id数值、crop_cycle_id字符串 | 作物轮次 |

所有行包含同一batch/snapshot/metric/version/window/set上下文。按表中类型键排序去重；同键证据不一致则记录冲突并拒绝发布，不用“最后一行覆盖”。证据数组也排序去重，不改变原事件顺序事实；行为先后仍由原始ts/event_seq回查。不同实体不得压缩成role_id。

### 7.36 行数、数值与引用校验

ratio：分子与分母各一文件，分子键集合为分母子集；行数分别等于numerator_value/denominator_value，sample_count=denominator_value，sample_members_ref=null。count：sample文件行数=sample_count=metric_value，两个比例值和引用为null；空文件产生0。mean/quantile：sample文件每行含合法sample_value，行数=sample_count；两个比例值/引用为null；空样本metric_value=null。eligible_entity_count是样本资格筛选后、剔除缺失计量证据前的实体数；ratio等于分母数，count等于样本数；mean/quantile可大于sample_count。excluded_incomplete_count对候选范围中因观察或必要证据不完整被排除的实体去重计数，明确不含因业务条件不适用或用户筛选被排除者。

引用打不开、哈希不符、重复键、行数不符、指标/批次/快照上下文不符或重新筛选成员不一致，均阻止发布。合格空集合和质量失败不是同一结果。

### 7.37 技术描述与幂等发布

每个Hresult目录的result-context.json记录八项逻辑键、完整group_by数组、筛选表达、实际窗口/接收资格、Hdef、各成员ref/哈希/行数、批次基础输入摘要和CJ02-1版本；属于任务技术元数据，不新增核心对象或metric_results字段。先完整写入不可变成员文件并逐项验证，再发布metric_results行；失败不发布半成品。相同Hresult若已有内容则逐字节比对，相同复用，不同报冲突。旧快照文件永不覆盖；迟到纳入新快照重新计算成员与结果。

### 7.38 示例与验收约束

对象键输入顺序不同的同一filter必须同签名；字符串"1"与数值1必须不同；相同输入的JSONL文件顺序与哈希相同。空count文件合法且结果0；空ratio分母文件合法且值null；mean/quantile空sample文件值null。删除成员文件、改一字节、少一行或出现重复实体均触发发布阻断。运行时数据与SQL尚未执行，本节为正式可实施契约，运行验证仍须实际执行。


## 第 8 章：55 项指标字典（正式窗口）

〔C02-W01/C02-Q01〕本章每项的窗口和计算口径均已审核确认，现正式出版；不得自行变更定义。R-DEN恢复指标4、5、41的分母，F1—F5用于本轮纠错。所有指标必须统一批次、快照、filter_json/group_by/group_key；比例分子必须是同一资格分母的子集。Q(W)详见第9章。

| window_id | 实际范围 | 完整资格 | 指标序号 |
|---|---|---|---|
| snapshot_asof | 批次人口全集；行为取本批ts<O且ingested_at<P，无另加开始时间 | 人口仅需基础输入完整；行为Q(snapshot)要求P>=O及抽取/质量通过 | 1、2、4 |
| task_168h | [first_login_at,first_login_at+168h) | O>=终点，P>=终点，完整抽取和无相关关键冲突 | 3、5、6、10—52、55 |
| cohort_d1 | [D0+1日00:00,D0+2日00:00) | 完整D1自然日，不用首登后24h代替 | 7 |
| cohort_d3 | [D0+3日00:00,D0+4日00:00) | 完整D3自然日 | 8 |
| cohort_d7 | [D0+7日00:00,D0+8日00:00) | 完整D7自然日；不等于首登后168h | 9 |
| maturity_24h | [effective_mature_at,effective_mature_at+24h) | 同时要求角色Q(task168)、播种和成熟在task168；O/P>=24h终点；53另需成熟时离线 | 53、54 |

#### 1. `generated_role_count`｜生成角色数

- **业务问题：**该批快照纳入多少初始化角色？
- **类型、单位、实体：**count；count；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`snapshot_asof`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**所属批次已锁定role_profiles人口全集；不要求存在行为事件。
- **分子/统计量：**不适用；计数样本角色。
- **分母/有效样本：**不适用；样本为通过批次基础输入校验的角色，应用同一附加筛选/分组。
- **完整观察与业务资格：**role_profiles与manifest/配置/输入摘要一致；人口无需events接收资格；若附加行为筛选则另验证其资格。
- **具体公式：**`COUNT_DISTINCT(role_id)；合法空集合=0`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**role_profiles.batch_id,role_id；manifest.batch_id及配置/批次输入摘要。正式依据：[08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**合法校验后空集合metric_value=0，sample_count=0，value_status=ok；质量错误不发布零值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；无行为人口可到role_profiles/manifest/配置结束血缘，记录no_behavior_event。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→role_profiles→manifest与批次配置；存在行为才附events。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**3名角色，2名无events→3；sample文件3行。
- **边界案例：**合法空筛选集合→0；无行为成员记录no_behavior_event，不伪造事件。
- **验收：**L4M01按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 2. `first_login_role_count`｜已合法首登角色数

- **业务问题：**多少生成角色实际首次登录？
- **类型、单位、实体：**count；count；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`snapshot_asof`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**所属批次开始至 observation_cutoff_at 的当前快照（无另设下界）；事件双截止与Q(snapshot_asof)成立。
- **分子/统计量：**不适用；首登去重角色集合。
- **分母/有效样本：**不适用；样本为当前快照有合法首次LoginRole的角色。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`COUNT_DISTINCT(role_id WHERE 合法首登已纳入)；空集合=0`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**role_features.first_login_observed_flag,first_login_event_id；session_facts.login_event_id；events.event_id,ts,event_seq,ingested_at。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**合法校验后空集合metric_value=0，sample_count=0，value_status=ok；质量错误不发布零值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；无行为人口可到role_profiles/manifest/配置结束血缘，记录no_behavior_event。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**同角色重复投递首登只计1。
- **边界案例：**已完整抽取但无首登→0；抽取故障不能发布0。
- **验收：**L4M02按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 3. `task_168h_eligible_count`｜168 小时任务观察合格角色数

- **业务问题：**多少首登角色具备完整任务窗口？
- **类型、单位、实体：**count；count；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；168h资格角色。
- **分母/有效样本：**不适用；样本为存在合法首登且Q(W)完整的角色。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`COUNT_DISTINCT(Q(W)合格role_id)；合法空集合=0`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**role_features.first_login_at,task_168h_end_at,task_168h_eligible_flag；快照双截止和质量记录。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**合法校验后空集合metric_value=0，sample_count=0，value_status=ok；质量错误不发布零值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；无行为人口可到role_profiles/manifest/配置结束血缘，记录no_behavior_event。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**3人中2人完整168h→2。
- **边界案例：**无人已满168h且抽取正常→0；观察不足者不假定未完成。
- **验收：**L4M03按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 4. `avg_session_count`｜平均合法会话数

- **业务问题：**统计人群平均有多少次合法会话？
- **类型、单位、实体：**mean；count；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`snapshot_asof`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**所属批次开始至 observation_cutoff_at 的当前快照（无另设下界）；事件双截止与Q(snapshot_asof)成立。
- **分子/统计量：**不适用；sample_value=该角色合法session_id去重数。
- **分母/有效样本：**不适用比例分母；有效样本为当前快照已观察合法首登的角色，每角色一个合法会话次数值。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`SUM(各首登角色合法会话数)/首登样本角色数；无样本null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**role_features.first_login_observed_flag；session_facts.role_id,session_id,login_event_id,login_at。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**2名首登角色会话数1、3→均值2；未首登角色不入样本。
- **边界案例：**合法首登角色0人→null/no_valid_sample；同一会话多事件不多计。
- **验收：**L4M04按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 5. `cross_session_task_role_rate`｜跨会话任务角色比例

- **业务问题：**多少角色的主线生命周期跨越多个会话？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中至少一项主线任务在W内按B-1生命周期规则有>=2个合法会话归属的角色。
- **分母/有效样本：**完整观察首登后168h、Q(W)合格的角色。
- **完整观察与业务资格：**截取任务生命周期与W交集，按真实ts/event_seq纳入会话事件后重算；沿用B-1会话涉及口径，不要求每会话直接推进，但须有窗口内合法事件证明归属。禁用整个快照的has_cross_session_task_flag代替。
- **具体公式：**`COUNT_DISTINCT(窗口内某任务涉及>=2合法会话的role_id)/COUNT_DISTINCT(Q(W)角色)`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,started_at,start_event_id,completed_at,complete_event_id；events.ts,event_seq,session_id；session_facts.session_id,login_event_id。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名合格角色中3人在W内任务涉及2次会话→0.3。
- **边界案例：**第二会话只在W结束后出现→该角色不进分子。
- **验收：**L4M05按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 6. `cross_day_login_168h_rate`｜首登后 168 小时跨日登录率

- **业务问题：**完整任务窗内有多少角色跨自然日再次登录？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中W内至少一次合法LoginRole的北京时间日期严格晚于首登日期的角色。
- **分母/有效样本：**Q(W)完整角色。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**session_facts.login_at,login_date,login_event_id；role_features.first_login_date。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10人中4人在W内另一天登录→0.4。
- **边界案例：**W外跨日登录不计，当前快照cross_day_return_flag不能直接替代。
- **验收：**L4M06按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 7. `d1_retention_rate`｜D1自然日留存率

- **业务问题：**首登后第 1 个自然日有多少合格角色再次合法登录？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`cohort_d1`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[DATE(first_login_at)+1自然日00:00,DATE(first_login_at)+2自然日00:00)，Asia/Shanghai；Q(W)完整。
- **分子/统计量：**分母中该自然日内至少一次合法新LoginRole的角色。
- **分母/有效样本：**存在合法首登且该D1自然日Q(W)完整的角色。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**role_features.first_login_date,d1_eligible_flag,d1_returned_flag；session_facts.login_at,login_event_id。正式依据：[07-03 §15](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**5名整日合格角色中2名登录→0.4。
- **边界案例：**截止在当日23:59未满整日→排除；截止恰次日00:00可完整覆盖。
- **验收：**L4M07按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 8. `d3_retention_rate`｜D3自然日留存率

- **业务问题：**首登后第 3 个自然日有多少合格角色再次合法登录？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`cohort_d3`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[DATE(first_login_at)+3自然日00:00,DATE(first_login_at)+4自然日00:00)，Asia/Shanghai；Q(W)完整。
- **分子/统计量：**分母中该自然日内至少一次合法新LoginRole的角色。
- **分母/有效样本：**存在合法首登且该D3自然日Q(W)完整的角色。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**role_features.first_login_date,d3_eligible_flag,d3_returned_flag；session_facts.login_at,login_event_id。正式依据：[07-03 §15](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**5名整日合格角色中2名登录→0.4。
- **边界案例：**截止在当日23:59未满整日→排除；截止恰次日00:00可完整覆盖。
- **验收：**L4M08按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 9. `d7_retention_rate`｜D7自然日留存率

- **业务问题：**首登后第 7 个自然日有多少合格角色再次合法登录？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`cohort_d7`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[DATE(first_login_at)+7自然日00:00,DATE(first_login_at)+8自然日00:00)，Asia/Shanghai；Q(W)完整。
- **分子/统计量：**分母中该自然日内至少一次合法新LoginRole的角色。
- **分母/有效样本：**存在合法首登且该D7自然日Q(W)完整的角色。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**role_features.first_login_date,d7_eligible_flag,d7_returned_flag；session_facts.login_at,login_event_id。正式依据：[07-03 §15](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**5名整日合格角色中2名登录→0.4。
- **边界案例：**D7自然日结束可晚于首登+168h；满168h不代表D7完整。
- **验收：**L4M09按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 10. `t01_start_rate_168h`｜T01 168 小时阶段开始率

- **业务问题：**合格候选中多少人合法开始 T01？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T01合法TaskStart发生在W的角色
- **分母/有效样本：**Q(W)完整首登角色
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,started_at,start_event_id；前置任务completed_at,complete_event_id；events.ts,event_seq。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名资格角色中8名开始T01→0.8。
- **边界案例：**仅到达前任务但未合法完成，不进后阶段分母。
- **验收：**L4M10按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 11. `t01_stage_completion_rate_168h`｜T01 168 小时阶段内完成率

- **业务问题：**合法开始 T01 的人中多少人在窗口内正式完成？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T01合法TaskStart与TaskComplete均在W且状态机校验通过的角色
- **分母/有效样本：**Q(W)完整首登角色，且T01已在W合法开始。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.started_at,completed_at,start_event_id,complete_event_id,task_status。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**8名合法开始中6名在W完成→0.75。
- **边界案例：**progress_ratio=1但TaskComplete未进入快照仍不计完成。
- **验收：**L4M11按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 12. `t01_adjacent_completion_rate_168h`｜T01 168 小时相邻完成转化率

- **业务问题：**合格候选中多少人正式完成 T01？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T01合法TaskStart与TaskComplete均在W且状态机校验通过的角色
- **分母/有效样本：**Q(W)完整首登角色
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**前置/当前task_facts.completed_at,complete_event_id；当前started_at,start_event_id。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名相邻资格角色中6名完成→0.6。
- **边界案例：**完成事件位于W右端点，不纳入此168h转化。
- **验收：**L4M12按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 13. `t02_start_rate_168h`｜T02 168 小时阶段开始率

- **业务问题：**合格候选中多少人合法开始 T02？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T02合法TaskStart发生在W的角色
- **分母/有效样本：**Q(W)完整且前置T01有合法TaskComplete、完成时刻位于W的角色
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,started_at,start_event_id；前置任务completed_at,complete_event_id；events.ts,event_seq。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名资格角色中8名开始T02→0.8。
- **边界案例：**仅到达前任务但未合法完成，不进后阶段分母。
- **验收：**L4M13按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 14. `t02_stage_completion_rate_168h`｜T02 168 小时阶段内完成率

- **业务问题：**合法开始 T02 的人中多少人在窗口内正式完成？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T02合法TaskStart与TaskComplete均在W且状态机校验通过的角色
- **分母/有效样本：**Q(W)完整且前置T01有合法TaskComplete、完成时刻位于W的角色，且T02已在W合法开始。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.started_at,completed_at,start_event_id,complete_event_id,task_status。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**8名合法开始中6名在W完成→0.75。
- **边界案例：**progress_ratio=1但TaskComplete未进入快照仍不计完成。
- **验收：**L4M14按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 15. `t02_adjacent_completion_rate_168h`｜T02 168 小时相邻完成转化率

- **业务问题：**合格候选中多少人正式完成 T02？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T02合法TaskStart与TaskComplete均在W且状态机校验通过的角色
- **分母/有效样本：**Q(W)完整且前置T01有合法TaskComplete、完成时刻位于W的角色
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**前置/当前task_facts.completed_at,complete_event_id；当前started_at,start_event_id。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名相邻资格角色中6名完成→0.6。
- **边界案例：**完成事件位于W右端点，不纳入此168h转化。
- **验收：**L4M15按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 16. `t03_start_rate_168h`｜T03 168 小时阶段开始率

- **业务问题：**合格候选中多少人合法开始 T03？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T03合法TaskStart发生在W的角色
- **分母/有效样本：**Q(W)完整且前置T02有合法TaskComplete、完成时刻位于W的角色
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,started_at,start_event_id；前置任务completed_at,complete_event_id；events.ts,event_seq。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名资格角色中8名开始T03→0.8。
- **边界案例：**仅到达前任务但未合法完成，不进后阶段分母。
- **验收：**L4M16按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 17. `t03_stage_completion_rate_168h`｜T03 168 小时阶段内完成率

- **业务问题：**合法开始 T03 的人中多少人在窗口内正式完成？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T03合法TaskStart与TaskComplete均在W且状态机校验通过的角色
- **分母/有效样本：**Q(W)完整且前置T02有合法TaskComplete、完成时刻位于W的角色，且T03已在W合法开始。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.started_at,completed_at,start_event_id,complete_event_id,task_status。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**8名合法开始中6名在W完成→0.75。
- **边界案例：**progress_ratio=1但TaskComplete未进入快照仍不计完成。
- **验收：**L4M17按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 18. `t03_adjacent_completion_rate_168h`｜T03 168 小时相邻完成转化率

- **业务问题：**合格候选中多少人正式完成 T03？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T03合法TaskStart与TaskComplete均在W且状态机校验通过的角色
- **分母/有效样本：**Q(W)完整且前置T02有合法TaskComplete、完成时刻位于W的角色
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**前置/当前task_facts.completed_at,complete_event_id；当前started_at,start_event_id。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名相邻资格角色中6名完成→0.6。
- **边界案例：**完成事件位于W右端点，不纳入此168h转化。
- **验收：**L4M18按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 19. `t04_start_rate_168h`｜T04 168 小时阶段开始率

- **业务问题：**合格候选中多少人合法开始 T04？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T04合法TaskStart发生在W的角色
- **分母/有效样本：**Q(W)完整且前置T03有合法TaskComplete、完成时刻位于W的角色
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,started_at,start_event_id；前置任务completed_at,complete_event_id；events.ts,event_seq。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名资格角色中8名开始T04→0.8。
- **边界案例：**仅到达前任务但未合法完成，不进后阶段分母。
- **验收：**L4M19按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 20. `t04_stage_completion_rate_168h`｜T04 168 小时阶段内完成率

- **业务问题：**合法开始 T04 的人中多少人在窗口内正式完成？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T04合法TaskStart与TaskComplete均在W且状态机校验通过的角色
- **分母/有效样本：**Q(W)完整且前置T03有合法TaskComplete、完成时刻位于W的角色，且T04已在W合法开始。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.started_at,completed_at,start_event_id,complete_event_id,task_status。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**8名合法开始中6名在W完成→0.75。
- **边界案例：**progress_ratio=1但TaskComplete未进入快照仍不计完成。
- **验收：**L4M20按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 21. `t04_adjacent_completion_rate_168h`｜T04 168 小时相邻完成转化率

- **业务问题：**合格候选中多少人正式完成 T04？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T04合法TaskStart与TaskComplete均在W且状态机校验通过的角色
- **分母/有效样本：**Q(W)完整且前置T03有合法TaskComplete、完成时刻位于W的角色
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**前置/当前task_facts.completed_at,complete_event_id；当前started_at,start_event_id。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名相邻资格角色中6名完成→0.6。
- **边界案例：**完成事件位于W右端点，不纳入此168h转化。
- **验收：**L4M21按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 22. `t05_start_rate_168h`｜T05 168 小时阶段开始率

- **业务问题：**合格候选中多少人合法开始 T05？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T05合法TaskStart发生在W的角色
- **分母/有效样本：**Q(W)完整且前置T04有合法TaskComplete、完成时刻位于W的角色
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,started_at,start_event_id；前置任务completed_at,complete_event_id；events.ts,event_seq。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名资格角色中8名开始T05→0.8。
- **边界案例：**仅到达前任务但未合法完成，不进后阶段分母。
- **验收：**L4M22按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 23. `t05_stage_completion_rate_168h`｜T05 168 小时阶段内完成率

- **业务问题：**合法开始 T05 的人中多少人在窗口内正式完成？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T05合法TaskStart与TaskComplete均在W且状态机校验通过的角色
- **分母/有效样本：**Q(W)完整且前置T04有合法TaskComplete、完成时刻位于W的角色，且T05已在W合法开始。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.started_at,completed_at,start_event_id,complete_event_id,task_status。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**8名合法开始中6名在W完成→0.75。
- **边界案例：**progress_ratio=1但TaskComplete未进入快照仍不计完成。
- **验收：**L4M23按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 24. `t05_adjacent_completion_rate_168h`｜T05 168 小时相邻完成转化率

- **业务问题：**合格候选中多少人正式完成 T05？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**其中T05合法TaskStart与TaskComplete均在W且状态机校验通过的角色
- **分母/有效样本：**Q(W)完整且前置T04有合法TaskComplete、完成时刻位于W的角色
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**前置/当前task_facts.completed_at,complete_event_id；当前started_at,start_event_id。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名相邻资格角色中6名完成→0.6。
- **边界案例：**完成事件位于W右端点，不纳入此168h转化。
- **验收：**L4M24按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 25. `t01_avg_completed_active_seconds`｜T01 已完成任务平均有效操作秒数

- **业务问题：**完成 T01 的有效样本平均实际操作多久？
- **类型、单位、实体：**mean；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.task_active_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T01合法开始及完成均在W、task_active_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`SUM(sample_value)/n；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,task_active_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**有效样本10、20、30秒→均值20。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M25按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 26. `t01_p50_elapsed_seconds`｜T01 完整经过时间 P50

- **业务问题：**完成 T01 的完整自然经过时间在 P50 处是多少？
- **类型、单位、实体：**quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.elapsed_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T01合法开始及完成均在W、elapsed_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`Type7(sample_value,p=0.5)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10、20、30秒→P50=20。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M26按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 27. `t01_p90_elapsed_seconds`｜T01 完整经过时间 P90

- **业务问题：**完成 T01 的完整自然经过时间在 P90 处是多少？
- **类型、单位、实体：**quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.elapsed_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T01合法开始及完成均在W、elapsed_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`Type7(sample_value,p=0.9)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10、20、30秒→P90=28。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M27按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 28. `t02_avg_completed_active_seconds`｜T02 已完成任务平均有效操作秒数

- **业务问题：**完成 T02 的有效样本平均实际操作多久？
- **类型、单位、实体：**mean；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.task_active_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T02合法开始及完成均在W、task_active_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`SUM(sample_value)/n；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,task_active_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**有效样本10、20、30秒→均值20。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M28按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 29. `t02_p50_elapsed_seconds`｜T02 完整经过时间 P50

- **业务问题：**完成 T02 的完整自然经过时间在 P50 处是多少？
- **类型、单位、实体：**quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.elapsed_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T02合法开始及完成均在W、elapsed_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`Type7(sample_value,p=0.5)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10、20、30秒→P50=20。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M29按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 30. `t02_p90_elapsed_seconds`｜T02 完整经过时间 P90

- **业务问题：**完成 T02 的完整自然经过时间在 P90 处是多少？
- **类型、单位、实体：**quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.elapsed_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T02合法开始及完成均在W、elapsed_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`Type7(sample_value,p=0.9)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10、20、30秒→P90=28。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M30按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 31. `t03_avg_completed_active_seconds`｜T03 已完成任务平均有效操作秒数

- **业务问题：**完成 T03 的有效样本平均实际操作多久？
- **类型、单位、实体：**mean；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.task_active_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T03合法开始及完成均在W、task_active_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`SUM(sample_value)/n；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,task_active_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**有效样本10、20、30秒→均值20。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M31按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 32. `t03_p50_elapsed_seconds`｜T03 完整经过时间 P50

- **业务问题：**完成 T03 的完整自然经过时间在 P50 处是多少？
- **类型、单位、实体：**quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.elapsed_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T03合法开始及完成均在W、elapsed_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`Type7(sample_value,p=0.5)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10、20、30秒→P50=20。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M32按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 33. `t03_p90_elapsed_seconds`｜T03 完整经过时间 P90

- **业务问题：**完成 T03 的完整自然经过时间在 P90 处是多少？
- **类型、单位、实体：**quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.elapsed_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T03合法开始及完成均在W、elapsed_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`Type7(sample_value,p=0.9)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10、20、30秒→P90=28。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M33按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 34. `t04_avg_completed_active_seconds`｜T04 已完成任务平均有效操作秒数

- **业务问题：**完成 T04 的有效样本平均实际操作多久？
- **类型、单位、实体：**mean；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.task_active_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T04合法开始及完成均在W、task_active_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`SUM(sample_value)/n；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,task_active_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**有效样本10、20、30秒→均值20。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M34按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 35. `t04_p50_elapsed_seconds`｜T04 完整经过时间 P50

- **业务问题：**完成 T04 的完整自然经过时间在 P50 处是多少？
- **类型、单位、实体：**quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.elapsed_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T04合法开始及完成均在W、elapsed_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`Type7(sample_value,p=0.5)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10、20、30秒→P50=20。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M35按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 36. `t04_p90_elapsed_seconds`｜T04 完整经过时间 P90

- **业务问题：**完成 T04 的完整自然经过时间在 P90 处是多少？
- **类型、单位、实体：**quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.elapsed_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T04合法开始及完成均在W、elapsed_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`Type7(sample_value,p=0.9)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10、20、30秒→P90=28。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M36按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 37. `t05_avg_completed_active_seconds`｜T05 已完成任务平均有效操作秒数

- **业务问题：**完成 T05 的有效样本平均实际操作多久？
- **类型、单位、实体：**mean；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.task_active_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T05合法开始及完成均在W、task_active_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`SUM(sample_value)/n；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,task_active_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**有效样本10、20、30秒→均值20。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M37按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 38. `t05_p50_elapsed_seconds`｜T05 完整经过时间 P50

- **业务问题：**完成 T05 的完整自然经过时间在 P50 处是多少？
- **类型、单位、实体：**quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.elapsed_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T05合法开始及完成均在W、elapsed_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`Type7(sample_value,p=0.5)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10、20、30秒→P50=20。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M38按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 39. `t05_p90_elapsed_seconds`｜T05 完整经过时间 P90

- **业务问题：**完成 T05 的完整自然经过时间在 P90 处是多少？
- **类型、单位、实体：**quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=task_facts.elapsed_seconds
- **分母/有效样本：**不适用比例分母；样本为Q(W)完整、T05合法开始及完成均在W、elapsed_seconds必要证据完整的任务。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`Type7(sample_value,p=0.9)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10、20、30秒→P90=28。
- **边界案例：**未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。
- **验收：**L4M39按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 40. `tutorial_fishing_first_attempt_success_rate`｜首次教学尝试成功率

- **业务问题：**首次合法教学尝试有多少角色成功？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中该首次教学尝试outcome=success且is_success=true的角色。
- **分母/有效样本：**Q(W)完整、合法开始T03且首次合法教学fishing_attempt发生在W的角色。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**fishing_attempt_facts.event_id,attempted_at,activity_context,task_id,attempt_index_context,outcome,is_success；T03开始证据。正式依据：[08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)；[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**100名首次尝试者99成功→0.99。
- **边界案例：**同角色多次尝试只选教学上下文第一条；自由首次尝试不能替代。
- **验收：**L4M40按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 41. `tutorial_fishing_catch_rate`｜教学钓获角色率

- **业务问题：**进入教学钓鱼的人有多少最终钓获？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中W内至少一次合法教学fishing_attempt成功的角色。
- **分母/有效样本：**Q(W)完整且在W内合法TaskStart(T03)的角色（含尚未尝试者）。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.started_at,start_event_id；fishing_attempt_facts.attempted_at,activity_context,task_id,is_success,event_id。正式依据：[08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)；[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名合法开始T03中6名教学钓获→0.6。
- **边界案例：**教学钓获之后未回接仍计钓获，不计TaskComplete；自由钓获不充当教学钓获。
- **验收：**L4M41按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 42. `tutorial_fishing_attempt_success_rate`｜教学钓鱼尝试成功率

- **业务问题：**合法教学尝试中多少次成功？
- **类型、单位、实体：**ratio；ratio；fishing_attempt；成员唯一键 `event_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中outcome=success且is_success=true的尝试。
- **分母/有效样本：**Q(W)合格角色在W内实际发生的合法教学T03钓鱼尝试，成功失败均计。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**fishing_attempt_facts.event_id,role_id,attempted_at,activity_context,task_id,outcome,is_success。正式依据：[08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按fishing_attempt的`event_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=fishing_attempt，entity_key含event_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**5次尝试3成功→0.6，角色数不参与分母。
- **边界案例：**一人多次尝试分别计数；重复投递同event_id仅一次。
- **验收：**L4M42按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 43. `tutorial_return_after_catch_rate`｜钓获后教学回接完成率

- **业务问题：**已钓获角色有多少完成回接节点？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中在W内随后合法TaskProgress(T03,fishing_step:1→2)完成回接的角色。
- **分母/有效样本：**Q(W)完整且W内已有合法首次教学成功钓获的角色。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**fishing_attempt_facts.event_id,is_success,attempted_at；events.details.task_id,progress_key,value_before,value_after,ts,event_seq。正式依据：[07-02](../../01_现行正式规范/01_公共规则/07-02_十类事件Schema与行为状态约束_V1.4.md)；[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名教学钓获者8名回接→0.8。
- **边界案例：**钓获/回接/交付分别取真实进度事件；只有钓获不计回接。
- **验收：**L4M43按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 44. `free_fishing_participation_rate`｜自由钓鱼参与率

- **业务问题：**解锁自由钓鱼的人有多少实际参与？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中解锁后在W内至少一次合法activity_context=free、task_id=null的fishing_attempt角色。
- **分母/有效样本：**Q(W)完整且W内首次教学钓获成功、由此已解锁free_fishing的角色。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**fishing_attempt_facts.attempted_at,activity_context,task_id,event_id,is_success；教学成功事件与自由事件的ts/event_seq。正式依据：[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)；[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名解锁者4名自由钓鱼→0.4。
- **边界案例：**解锁本身不代表实际参与；W外自由尝试不计。
- **验收：**L4M44按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 45. `party_signup_rate`｜T04 合法报名率

- **业务问题：**具备 T04 报名资格的角色中有多少实际成功报名？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中signup_at在W的合法成功party_signup角色。
- **分母/有效样本：**Q(W)完整、W内合法开始T04且窗口内存在至少一次符合T04条件的可执行报名机会的角色。
- **完整观察与业务资格：**报名机会用当前批次排期、真实会话/预算与任务状态按T04重放验证；报名动作须实际完成。目标场次可在W外，本指标只统计报名时刻；入场指标另用场次时间。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.started_at,start_event_id；party_registration_facts.signup_at,registration_event_id；party_slots.scheduled_start_at；会话与T04资格配置。正式依据：[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)；[08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名有资格角色中7名成功报名→0.7。
- **边界案例：**无合法未来场次者不进可报名分母；不能以无报名反推无资格。
- **验收：**L4M45按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 46. `party_entry_rate`｜派对报名入场率

- **业务问题：**已得到判定结果的报名中有多少实际合法入场？
- **类型、单位、实体：**ratio；ratio；party_registration；成员唯一键 `registration_event_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中entered_flag=true且entry_event_id关联合法PartyMatchStart的报名。
- **分母/有效样本：**Q(W)角色的合法报名，signup_at及scheduled_start_at均在W；已获得合法入场或F01明确missed判定的报名次数。
- **完整观察与业务资格：**F01/F02完整适用；开场时刻是本指标时间锚点；待判定registered和待关联/冲突报名不进已判定分母，迟到日志按新快照重算。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**party_registration_facts.registration_event_id,signup_at,scheduled_start_at,entered_flag,missed_flag,registration_status,entry_event_id；party_slots/party_instance_registry。正式依据：[08-02B-2 §F01/F02](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)；[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按party_registration的`registration_event_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=party_registration，entity_key含registration_event_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**80次已判定报名60次入场→0.75。
- **边界案例：**未开场或关键入场证据冲突不能直接算missed；场次在W外不进本指标。
- **验收：**L4M46按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 47. `party_missed_rate`｜派对报名错过率

- **业务问题：**已得到判定结果的报名中有多少被当前快照判定错过？
- **类型、单位、实体：**ratio；ratio；party_registration；成员唯一键 `registration_event_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中registration_status=missed、missed_flag=true、entered_flag=false的报名。
- **分母/有效样本：**Q(W)角色的合法报名，signup_at及scheduled_start_at均在W；已获得合法入场或F01明确missed判定的报名次数。
- **完整观察与业务资格：**F01/F02完整适用；开场时刻是本指标时间锚点；待判定registered和待关联/冲突报名不进已判定分母，迟到日志按新快照重算。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**party_registration_facts.registration_event_id,signup_at,scheduled_start_at,entered_flag,missed_flag,registration_status,entry_event_id；party_slots/party_instance_registry。正式依据：[08-02B-2 §F01/F02](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)；[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按party_registration的`registration_event_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=party_registration，entity_key含registration_event_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**80次已判定报名20次missed→0.25。
- **边界案例：**未开场或关键入场证据冲突不能直接算missed；场次在W外不进本指标。
- **验收：**L4M47按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 48. `party_normal_completion_rate`｜派对正常结算率

- **业务问题：**具有合法完整结束证据的参与中有多少正常结算？
- **类型、单位、实体：**ratio；ratio；party_session；成员唯一键 `role_id,party_instance_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中end_reason=completed、normal_completion_flag=true、early_leave_flag=false的参与。
- **分母/有效样本：**Q(W)角色的合法教学参与，started_at、ended_at均在W；end_event_id非null，end_reason∈{completed,left}且结束证据完整。
- **完整观察与业务资格：**实际结算/离场时间ended_at为结束锚点；验证end_event_id对应PartyMatchEnd的details.end_reason及两个事实标记一致；缺结束者排除，不当失败。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**party_session_facts.started_at,ended_at,end_event_id,end_reason,normal_completion_flag,early_leave_flag,registration_event_id；events.details.end_reason。正式依据：[08-02B-2 §4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)；[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按party_session的`role_id,party_instance_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=party_session，entity_key含role_id,party_instance_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**50次完整结束参与40次正常结算→0.8。
- **边界案例：**end_event_id缺失不能只凭flag计入；同一参与重复记录须去重或报冲突。
- **验收：**L4M48按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 49. `party_early_leave_rate`｜派对提前离场率

- **业务问题：**具有合法完整结束证据的参与中有多少提前离场？
- **类型、单位、实体：**ratio；ratio；party_session；成员唯一键 `role_id,party_instance_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中end_reason=left、early_leave_flag=true、normal_completion_flag=false的参与。
- **分母/有效样本：**Q(W)角色的合法教学参与，started_at、ended_at均在W；end_event_id非null，end_reason∈{completed,left}且结束证据完整。
- **完整观察与业务资格：**实际结算/离场时间ended_at为结束锚点；验证end_event_id对应PartyMatchEnd的details.end_reason及两个事实标记一致；缺结束者排除，不当失败。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**party_session_facts.started_at,ended_at,end_event_id,end_reason,normal_completion_flag,early_leave_flag,registration_event_id；events.details.end_reason。正式依据：[08-02B-2 §4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)；[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按party_session的`role_id,party_instance_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=party_session，entity_key含role_id,party_instance_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**50次完整结束参与10次提前离场→0.2。
- **边界案例：**end_event_id缺失不能只凭flag计入；同一参与重复记录须去重或报冲突。
- **验收：**L4M49按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 50. `tutorial_crop_plant_rate`｜T05 教学小麦播种率

- **业务问题：**已合法开始 T05 的角色中有多少实际播种？
- **类型、单位、实体：**ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中W内有合法教学小麦PlantResult的角色。
- **分母/有效样本：**Q(W)完整且W内合法开始T05的角色。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**task_facts.started_at,start_event_id；crop_cycle_facts.planted_at,plant_event_id,activity_context,task_id,crop_id。正式依据：[08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10名T05已开始角色6名播种→0.6。
- **边界案例：**仅解锁/选择农场而无实际播种不进分子。
- **验收：**L4M50按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 51. `tutorial_crop_boost_rate`｜教学轮次加速使用率

- **业务问题：**具备完整加速机会观察的教学轮次中有多少实际成功加速？
- **类型、单位、实体：**ratio；ratio；crop_cycle；成员唯一键 `role_id,crop_cycle_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中boost_used=true且boost_event_id合法、boost_used_at位于W内并满足boost_used_at<natural_mature_at、实际操作起点>=boost_available_at的轮次。成功加速本身形成effective_mature_at，不以此相同终点排除成功事件。
- **分母/有效样本：**Q(W)完整角色在W播种的合法教学小麦轮次；boost_available_at在W且早于natural_mature_at，开放时仍growing并具有T05药水资格。机会观察区间截至min(natural_mature_at,W结束)，由Q(W)及当前接收完整性覆盖；不要求玩家已经选择使用。
- **完整观察与业务资格：**到达开放只表示机会；按T05/D02/D03校验实际用药，已离线不伪造用药；当前所有必要资格和数据完整性已验证。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**crop_cycle_facts.planted_at,boost_available_at,boost_used,boost_used_at,boost_event_id,effective_mature_at；T05配置及会话证据。正式依据：[08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)；[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按crop_cycle的`role_id,crop_cycle_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=crop_cycle，entity_key含role_id,crop_cycle_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**40轮合格机会中10轮合法加速→0.25。
- **边界案例：**未到开放或观察不足排除；boost_used=false不解释为拒绝次数。
- **验收：**L4M51按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 52. `tutorial_crop_natural_maturity_rate`｜教学轮次自然成熟率

- **业务问题：**已实际成熟且方式明确的教学轮次中有多少自然成熟？
- **类型、单位、实体：**ratio；ratio；crop_cycle；成员唯一键 `role_id,crop_cycle_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**分母中maturity_mode=natural的轮次。
- **分母/有效样本：**Q(W)完整角色在W合法播种且实际成熟时刻在W的教学小麦轮次，maturity_mode∈{natural,boosted}。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**crop_cycle_facts.planted_at,effective_mature_at,maturity_mode,crop_status_asof,plant_event_id,boost_event_id。正式依据：[08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按crop_cycle的`role_id,crop_cycle_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=crop_cycle，entity_key含role_id,crop_cycle_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**80轮确定成熟方式中60轮自然→0.75。
- **边界案例：**预计成熟在W但实际尚未成熟不计；growing的mode=null不能预记natural。
- **验收：**L4M52按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 53. `tutorial_crop_return_within_24h_rate`｜教学作物成熟后 24 小时回访率

- **业务问题：**完整观察成熟后 24 小时的教学轮次中有多少在收割前发生新登录？
- **类型、单位、实体：**ratio；ratio；crop_cycle；成员唯一键 `role_id,crop_cycle_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`maturity_24h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**组合资格：角色Q(task_168h)完整，合法教学小麦planted_at及effective_mature_at在task_168h内；行为W24=[effective_mature_at,effective_mature_at+24h)，Q(W24)完整。24h终点可超出168h终点，行为按W24统计。
- **分子/统计量：**分母中W24内、实际合法收割之前有合法新LoginRole的轮次；first_login_after_maturity_at经F03顺序校验。
- **分母/有效样本：**满足组合资格、已经实际成熟的教学小麦轮次，且matured_while_offline_flag=true（成熟时可确认离线）。
- **完整观察与业务资格：**O>=W24终点，P>=W24终点，抽取完整且相关证据无关键冲突；成熟时刻本身须<O。离线标记false排除为不适用，null排除为证据不足；自然成熟同秒新登录可0秒。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**crop_cycle_facts.role_id,crop_cycle_id,planted_at,effective_mature_at,matured_while_offline_flag,first_login_after_maturity_at,harvested_at,harvest_event_id；LoginRole/HarvestResult/会话证据。正式依据：[08-02B-3 §F03](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)；本轮F2/F3/C02-W01。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按crop_cycle的`role_id,crop_cycle_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=crop_cycle，entity_key含role_id,crop_cycle_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**50轮离线成熟且24h完整观察中20轮收割前新登录→0.4。
- **边界案例：**成熟时在线即使随后登录，不进回访率分母；成熟时离线且同秒新登录，满足F03可计回访。
- **验收：**L4M53按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 54. `tutorial_crop_harvest_within_24h_rate`｜教学作物成熟后 24 小时收割率

- **业务问题：**完整观察成熟后 24 小时的教学轮次中有多少实际收割？
- **类型、单位、实体：**ratio；ratio；crop_cycle；成员唯一键 `role_id,crop_cycle_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`maturity_24h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**组合资格：角色Q(task_168h)完整，合法教学小麦planted_at及effective_mature_at在task_168h内；行为W24=[effective_mature_at,effective_mature_at+24h)，Q(W24)完整。24h终点可超出168h终点，行为按W24统计。
- **分子/统计量：**分母中harvest_event_id合法且harvested_at在W24的轮次。
- **分母/有效样本：**满足组合资格、已经实际成熟的教学小麦轮次。
- **完整观察与业务资格：**O>=W24终点，P>=W24终点，抽取完整且相关证据无关键冲突；成熟时刻本身须<O。不附加成熟时离线条件；收割操作起点须>=effective_mature_at。
- **具体公式：**`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**crop_cycle_facts.role_id,crop_cycle_id,planted_at,effective_mature_at,matured_while_offline_flag,first_login_after_maturity_at,harvested_at,harvest_event_id；LoginRole/HarvestResult/会话证据。正式依据：[08-02B-3 §F03](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)；本轮F2/F3/C02-W01。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按crop_cycle的`role_id,crop_cycle_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**numerator/denominator JSONL；entity_grain=crop_cycle，entity_key含role_id,crop_cycle_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**50轮24h完整观察中15轮合法收割→0.3。
- **边界案例：**O恰好等于24h终点可完整覆盖；O等于成熟时刻不能计成熟。
- **验收：**L4M54按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

#### 55. `tutorial_crop_mature_to_harvest_p50`｜教学作物成熟至收割耗时中位数

- **业务问题：**完整合法收割的教学轮次成熟后多久收割？
- **类型、单位、实体：**quantile；seconds；crop_cycle；成员唯一键 `role_id,crop_cycle_id`（外加batch_id、snapshot_id）。
- **正式 window_id：**`task_168h`〔C02-W01，已审核规则保留〕。
- **起止、锚点与组合资格：**W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。
- **分子/统计量：**不适用；sample_value=mature_to_harvest_seconds。
- **分母/有效样本：**不适用比例分母；样本为Q(W)角色在W合法播种、成熟并实际收割的教学小麦轮次，时间证据完整。
- **完整观察与业务资格：**Q(W)、合法事件、同批同快照及相同筛选/分组。
- **具体公式：**`Type7(mature_to_harvest_seconds,p=0.5)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。
- **真实字段与来源：**crop_cycle_facts.planted_at,effective_mature_at,harvested_at,harvest_event_id,mature_to_harvest_seconds。正式依据：[08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)。
- **去重规则：**先校验原始(batch_id,event_id)去重及事实主键，再按crop_cycle的`role_id,crop_cycle_id`排序去重；同键冲突阻止发布。
- **空集合、null及不完整观察：**无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。
- **筛选与分组：**第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。
- **成员引用：**sample JSONL；entity_grain=crop_cycle，entity_key含role_id,crop_cycle_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。
- **下钻路径：**metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。
- **正式 metric_version：**V1.0；定义内容与SHA-256登记于第13章，未产生运行结果。
- **正常案例：**10、20、30秒→P50=20。
- **边界案例：**未收割的mature_unharvested_seconds_asof不能代替完整耗时。
- **验收：**L4M55按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。

## 第 9 章：统一时间、接收与质量规则

### 9.1 Q(W)资格〔C02-Q01，已审核规则保留〕

事件集合E固定为所属批次去重并校验后的事件：ts<observation_cutoff_at（O）且ingested_at<processing_cutoff_at（P）。原始事件ts/event_seq不因迟到而改变。对有界左闭右开窗口W=[a,b)，完整观察的规则为：

1. a、b可由合法首登/成熟/自然日锚点确定且a<b，相关资格合法。
2. O>=b；窗口内使用a<=event.ts<b。O=b已经覆盖整个W，终点事件本来就不属于W。
3. P>=b为本轮最小接收范围条件；本次处理明确扫描当前接收区间ingested_at<P内全部已入库日志（含增量前缀已验证覆盖），不得只从部分分片或文件取样。
4. source_extract_complete=true、基础输入摘要通过、相关事件身份/外键/顺序无未解决关键冲突。抽取故障影响全局时不发布分析快照；仅局部缺证据时按现行质量规则排除/阻断对应结果并记录原因。
5. 该资格只描述当前P下已入库集合的完整性，不证明未来不再接收到ts落在W的迟到事件；未来纳入时生成可追溯新快照并重算。
6. 快照人口计数验证role_profiles/manifest及配置，不以每角色存在events作为资格。snapshot_asof行为计数使用P>=O及当前E；没有合法首登的生成角色仍保留人口身份。

P>=b是本版沿用的最小接收检查，不额外增加固定迟到宽限期。任务技术描述记录O、P、抽取范围/分片覆盖证明、source_extract_complete及相关质量结论；不新增任何事实字段。Q不成立但可确认未满窗者从分母排除；输入/抽取损坏不能以“未参与”代替。

### 9.2 三种不可混同的边界

- 自然成熟时刻t=O：因当前观察只包含t<O，不提前计成熟，也不纳入同秒LoginRole。
- maturity_24h终点b=O：W=[t,b)完整覆盖；只要P>=b及其余资格通过，即可计24h指标。
- T04场次开场t：F01仍要求O>t、P>t、合法报名/映射、完整抽取和无关键冲突；不能把此“点事件已跨过”的严格关系套到24h窗口终点。

D7自然日为D0+7日00:00到D0+8日00:00；角色周一19:00首登时，168h终点是下周一19:00，而D7自然日结束是下周二00:00。两个资格独立计算。

### 9.3 历史窗口与生命周期

当前role_features多数累计值属于snapshot_asof。task_168h的任务跨会话、跨日、玩法参与必须从当前有效事件与事实时间字段重新筛选W，不能直接使用整个快照的跨会话/回访布尔值。任务会话数沿用B-1的生命周期涉及口径：在任务TaskStart至合法TaskComplete（未完成截到窗口末）内，以实际合法事件的session_id去重并截取W；同秒以event_seq判定。没有实际窗口内归属事件，不借窗口外会话凑数。

派对报名率以signup_at锚定；入场/错过率以scheduled_start_at且报名也在W锚定；正常结算/提前离场率以实际ended_at并要求started_at在W。农场播种以planted_at，加速以机会开放及实际boost_used_at，成熟以effective_mature_at，收割以harvested_at；53/54明确组合task168资格与独立maturity24h行为窗。个体窗口不可改用统一日历周。

### 9.4 时长、空值与聚合

必要操作时间缺失不以0代替；完整总量不可只累计已知片段。count空集合为0；ratio零分母为null；mean/quantile空样本为null。0和false用于已确认零值/不成立，null逐字段区分不适用、未成熟/未完成、未具备资格或必要证据不足。质量阻断不发布正式数值。

任务有效操作按07-05的四类来源逐片段去重；wait_segment.wait_seconds与派对参与时长单独计算。T03成功尝试与进度变化不重复计时；T05播种、收割不再用通用动作重复计时。完整任务elapsed_seconds必须有真实开始与完成；不使用elapsed_until_snapshot_seconds替代。Type7先将完整有效样本升序x[1..n]，h=1+(n-1)p，j=floor(h)，g=h-j，Qp=(1-g)xj+g*x(j+1)，端点按x1/xn；保留sample_count及排除记录。

### 9.5 F01/F02/F03、输入完整性与迟到

F01 missed仅为特定快照下有充分资格的派生状态；F02待关联入场保留原始证据和质量信息，不能伪造报名或正式参与，相关冲突未解不能直接missed。后续合法关联补齐后新快照重算，旧快照保留。

F03自然成熟先按批次配置推导，再处理同秒玩家事件；成熟前可确认离线且同秒合法新登录，离线标记true和0秒回访可并存。加速成熟由实际ActionPerformed(use_acceleration)的event_seq决定；只凭时间相等不能称新回访。成熟后回访必须在实际收割之前，且收割操作开始>=effective_mature_at，boost_used_at<natural_mature_at。53指标额外要求matured_while_offline_flag=true，但不改其他事实字段的定义。

role_profiles、scenario_configs、party_slots、party_instance_registry按批次规范化摘要锁定；分析前全部验证，连同有效事件摘要、双截止、派生规则及配置进入snapshot_id稳定身份。相同输入复现，迟到/截止/版本变化新快照；成员与结果按第7章不可变路径保留。


### 9.6 可信发布校验入口〔RC-P01，本次定向补充〕

本节明确执行责任与发布前置条件，不改变第9.1—9.5的窗口资格、现有字段、指标成员或空集合规则。校验器、抽取器、指标执行协调器与发布器是处理流程中的职责，可以位于同一个受控离线程序，不要求新增服务、核心数据对象或事实表字段。

#### 9.6.1 参数信任边界

用户界面、外部请求和手工配置只可提交请求的batch_id、snapshot_id以及已登记的指标、筛选和分组选择。请求身份只是查找条件，不能充当已验证的存在性证明。inputs_verified、source_extract_complete、scope_quality_ok、实际双截止及输入摘要只能由下述可信校验流程读取实际文件并产生。界面不得勾选通过、覆写为true、传入自造校验记录，或通过请求参数绕过失败状态。收到外部提供的上述校验状态或覆盖值应拒绝使用，不得把它们直接绑定到参考SQL。

命名参数只是已验证执行上下文的适配形式。正式执行器不得提供绕开校验流程、直接接受任意同名参数的发布入口。校验结论必须绑定本次批次、快照、指标定义版本及哈希、window_id、规范化筛选与分组、实际输入摘要及双截止；不得复用其他快照、其他成员范围或输入变化之前的通过结论。

#### 9.6.2 正式计算前的验证顺序

1. **批次实际存在。**批次加载与完整性验证器从项目受控的批次输出中读取真实manifest及批次附属完整性清单，确认请求batch_id与内容一致，所需基础文件存在、可读、结构合法；禁止仅凭字符串、路径名、默认值或一张空视图声称批次存在。
2. **快照实际存在且归属正确。**快照验证器读取真实快照附属元数据及对应已生成的数据产物，确认(batch_id,snapshot_id)匹配、七项元数据完整；请求快照不存在、属于其他批次或未通过快照自身校验时，立即阻断。不能因查询没有匹配行而当作合法空集合。
3. **身份和双截止匹配。**从该快照读取observation_cutoff_at、processing_cutoff_at、derivation_version、source_events_sha256和可追溯的规则配置依据，按08-02B-1 V1.3的实际版本化算法复核snapshot_id；snapshot_created_at不加入身份。两截止与实际事件视图、事实产物及role_features的快照上下文一致，统一Asia/Shanghai。manifest中的截止是初始批次元数据，不强制迟到补算快照与初始截止相等；严禁只改SQL参数而继续使用旧snapshot_id。需要新的截止或事件集合时，先按既有规则形成并验证新快照。
4. **基础输入及完整性元数据匹配。**按08-02A V1.1和08-02B-1 V1.3验证role_profiles、scenario_configs、party_slots、party_instance_registry四类规范化内容摘要、算法版本、实际规则/配置版本及其批次归属；核对规范化有效事件集合与source_events_sha256一致，事件集合采用ts<O、ingested_at<P及现行去重/校验规则。基础输入摘要或稳定组合摘要必须参与该快照身份。事实和特征产物必须由同一已验证输入、双截止和派生版本形成，不能混入其他快照的缓存或文件。
5. **抽取范围和业务质量匹配。**抽取执行器依据本次处理任务实际扫描的文件/分片、接收范围覆盖证明及执行结果产生source_extract_complete。业务质量验证器对本指标所需实体及证据检查事件身份、主外键、会话、顺序、状态和既有资格，产生scope_quality_ok。它们均来自已有任务技术元数据与质量记录；仅有界面声明、文件非空或事件数量大于0不构成证明。抽取完整只覆盖当前已入库且符合接收截止的日志，不保证未来没有迟到。
6. **建立只读执行上下文。**协调器仅在上述所需校验全部通过后绑定SQL参数，固定输入版本/摘要和查询范围，并使用同一上下文执行聚合、成员回查和第7章定义/成员引用核验。读取期间输入变化时，重新校验或拒绝发布，不沿用旧通过状态。执行前与发布前必须保证使用的是同一组已验证产物；发布器不能只相信SQL返回了一个数字。

#### 9.6.3 状态的产生者、依据和消费方式

| 状态或参数 | 唯一可信来源与职责 | 必须验证的依据 | 正式使用方式 |
|---|---|---|---|
| batch_id、snapshot_id | 批次/快照加载器解析实际产物后返回 | 请求身份确实存在且归属相同批次 | 用已解析身份绑定，不直接信任请求字符串 |
| observation_cutoff_at、processing_cutoff_at | 快照验证器 | 七项快照元数据、身份、实际事件集合和派生产物一致 | 从同一快照绑定，不能由界面独立更改 |
| inputs_verified | 批次与快照完整性验证器 | 9.6.2的存在性、身份、元数据、四类基础输入及有效事件摘要检查 | 所需检查全部通过才为1；缺失、未知或失败均不通过 |
| source_extract_complete | 抽取执行器与完整性检查器 | 当前P范围的已入库日志扫描/分片覆盖及任务成功记录 | 行为指标据此使用现有Q(W)；不添加迟到宽限期 |
| scope_quality_ok | 业务质量验证器 | 当前指标及筛选/窗口/分组范围的必要证据与关联质量 | 不能因丢弃冲突证据就强行置1；失败阻断对应结果 |
| 指标/窗口/筛选/分组参数 | 定义加载器与协调器 | 第7章定义版本+SHA-256、参数枚举、规范化签名和许可范围 | 绑定同一结果身份与成员上下文；保留55项既有定义 |

正常的未满观察窗、尚无行为或已定义为不适用的null，仍按既有资格/字段规则处理，不自动视为质量失败；反之，无法确认身份或输入可信度的失败不能伪装成“没有合格样本”。局部待关联/证据未齐仍遵守B-1/B-2/B-3的质量与事实生成规则，不因此增加任务状态或事实字段。

人口指标也必须先确认真实批次与快照存在、归属和完整性正确，但生成角色成员仍来自role_profiles及批次依据，不要求每名角色都有events。已验证的空事件集合可以合法存在；不存在批次/快照与存在但合法空集合是两种不同情况。未参与其人口计算的行为资格不能被用于强制排除这些角色。

#### 9.6.4 失败、发布与留痕

任何必要校验失败、校验结论未知或上下文不匹配时，协调器不启动正式指标计算，发布器不写入正式metric_results或提交其成员引用。返回现有任务/质量流程的“未发布/校验失败”结果与具体原因；不得另造一条metric_value=0或null来占位，也不得让界面把无结果行自动补成已发布的0/null。

参考SQL保留gate防御性过滤，但gate不是可信校验器的替代品。即使gate产生零行或数据库返回了空集合，仍由发布器检查校验上下文，不能把身份不存在或校验失败当作合法空样本。只有验证通过后确实为空的members，才执行原有count=0、ratio零分母=null、mean/quantile无样本=null规则。

校验过程在已有任务元数据/质量记录中保留实际批次与快照、校验流程版本、输入/元数据摘要、双截止、指标范围、通过或失败结论及证据位置。以上为技术执行记录，不新增manifest、七项快照元数据、L3、role_features或metric_results字段；不改变第7章成员文件结构和签名输入。迟到日志进入新快照后重新产生校验结论，旧快照与旧成员文件保留。

## 第 10 章：指标查询与下钻契约

完整参考见[SQL查询与下钻验证手册V1.0](03_指标SQL查询与下钻验证手册_V1.0.md)。MySQL 8仅为阅读参考，未执行。所有示例先通过第9.6节的可信校验入口，再仅保留本查询实际需要的gate、筛选、事件或窗口CTE并形成members；聚合与成员输出复用同一组依赖。平均会话数与当前快照分组不附加168h资格；D1/D3/D7分别使用自然日资格。成员下钻仅替换最后一条SELECT，不另起无窗口或无筛选的裸表查询。

行为结果的成员→真实L3主键→events→配置/版本；人口结果允许成员→role_profiles→manifest/配置并明确无行为事件。第7章成员文件按真实实体键存储；报名、尝试、参与和作物轮次不得压成role_id。输入、引用或哈希校验失败时禁止发布。

代表SQL覆盖人口计数/空集合、平均会话、168h资格计数、五阶段漏斗、窗口内跨会话、D1/D3/D7、教学钓获/尝试、派对入场/错过/结算、离线成熟24h回访/收割、Type7及画像行为分组；不创建新的业务表。

## 第 11 章：验收要求

BF01—BF78 沿用现行三份事实表规范的正式定义，下表完整列出编号、测试、预期和来源位置；本次未运行测试。08-02C 新增 L4F（字段）、L4R（结果字段）、L4M（指标）及 L4W（窗口/血缘）独立编号，不占用 BF 编号。

| 编号 | 现行正式测试 | 预期 | 来源 |
|---|---|---|---|
| BF01 | 同一输入重复处理 | 相同 `snapshot_id` | [08-02B-1 L727](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF02 | 同批次改变处理截止 | 形成可追溯的新快照身份 | [08-02B-1 L728](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF03 | 同批次迟到事件补入 | 受影响事实可重算 | [08-02B-1 L729](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF04 | 不同生成批次使用同一角色编号 | 不发生跨批次串联 | [08-02B-1 L730](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF05 | 快照元数据完整性 | 七个字段齐全 | [08-02B-1 L731](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF06 | 截止边界事件 | 恰好位于截止时刻的事件不纳入 | [08-02B-1 L732](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF07 | 角色首次登录 | 生成合法会话事实 | [08-02B-1 L733](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF08 | 单角色多次登录 | 每次会话单独记录 | [08-02B-1 L734](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF09 | 正常收到 `SessionEnd` | `closed` 且完整耗时正确 | [08-02B-1 L735](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF10 | 缺少 `SessionEnd` | `end_unobserved`，完整耗时为 null | [08-02B-1 L736](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF11 | 退出事件迟到补入 | 后续快照正确更新会话 | [08-02B-1 L737](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF12 | 重复投递原始事件 | 不增加 `event_count` | [08-02B-1 L738](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF13 | 同一会话包含多项任务 | 只生成一条会话事实 | [08-02B-1 L739](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF14 | 有效首次登录角色 | 同快照生成五项任务状态 | [08-02B-1 L740](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF15 | 未实际解锁任务 | `locked` | [08-02B-1 L741](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF16 | 已解锁但未开始 | `available` | [08-02B-1 L742](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF17 | 任务已开始但未完成 | `in_progress` | [08-02B-1 L743](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF18 | 合法完成任务 | `completed` 并保留证据 | [08-02B-1 L744](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF19 | 同一任务跨三个会话 | 同快照仍只有一条任务事实 | [08-02B-1 L745](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF20 | T01/T02/T03 业务进度 | `progress_value` 与进度比一致 | [08-02B-1 L746](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF21 | T04/T05 当前业务进度 | 根据状态映射，不造额外进度事件 | [08-02B-1 L747](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF22 | 未完成任务 | `elapsed_seconds=null` | [08-02B-1 L748](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF23 | 四类有效操作时间重复计时 | 校验失败，不重复相加 | [08-02B-1 L749](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF24 | 无实际等待行为 | `task_wait_seconds=0` | [08-02B-1 L750](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF25 | 迟到完成事件导致后续任务解锁变化 | 相关任务事实和资格重新计算 | [08-02B-1 L751](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF26 | 成功或失败的合法钓鱼尝试 | 每条有效尝试生成一行事实 | [08-02B-2 L935](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF27 | 教学钓鱼和自由钓鱼混合发生 | `activity_context`、`task_id` 分类正确 | [08-02B-2 L936](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF28 | 多次钓鱼跨会话发生 | 两种尝试序号与历史成功失败计数正确 | [08-02B-2 L937](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF29 | 首次教学成功钓获 | 可以关联合法 `TaskProgress(0→1)`；迟到缺失时保留待补算关系 | [08-02B-2 L938](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF30 | 钓鱼事件重复投递或与进度重复计时 | 只生成一次尝试事实，不重复累加操作时间 | [08-02B-2 L939](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF31 | 成功报名合法未来场次 | 生成一行报名事实，正确关联 `party_slots` | [08-02B-2 L940](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF32 | 对同一有效场次重复报名 | 依据 T04 资格规则拒绝重复有效报名 | [08-02B-2 L941](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF33 | 已报名但开场尚未满足观察条件 | 保留 `registered`，结果标记不擅自判定 | [08-02B-2 L942](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF34 | 有效报名的错过判定与迟到入场补算 | 仅在观察截止严格覆盖开场判定、处理范围有效且关联证据完整时推导 `missed`；迟到合法入场进入新快照后按实际 `ts`、`event_seq` 重算，旧快照保留 | [08-02B-2 L943](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF35 | 报名提前量和主动等待 | 两种时间分别计算，不互相替代 | [08-02B-2 L944](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF36 | 等待片段跨场次、跨会话或时间重叠 | 只关联合法片段，不重复计时 | [08-02B-2 L945](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF37 | 合法实际入场 | 找到对应报名、场次、对局与原始事件 | [08-02B-2 L946](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF38 | 正常结算或提前离场 | `end_reason`、两个标记与参与时长正确 | [08-02B-2 L947](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF39 | 已入场但结束尚未观测 | 结束证据与完整参与时长为 null，不伪造结算 | [08-02B-2 L948](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF40 | 多次报名、错过、提前离场、最终完成 | 事实数量、任务结果及原始事件下钻一致 | [08-02B-2 L949](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF41 | 合法教学 `PlantResult` | 创建唯一轮次，字段关联正确 | [08-02B-3 L1026](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF42 | 播种事件重复投递或重复成功播种 | 不产生重复有效轮次 | [08-02B-3 L1027](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF43 | 按批次生效的自然成熟配置计算 | `natural_mature_at=planted_at+natural_growth_seconds`；当前基线预期为 86,400 秒 | [08-02B-3 L1028](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF44 | 按批次生效的加速提示配置计算 | `boost_available_at=planted_at+tutorial_prompt_delay_seconds`；当前基线预期为 300 秒，仅开放机会，不代表实际使用药水 | [08-02B-3 L1029](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF45 | D03 暂不使用药水 | 不产生成功加速事件，作物继续生长 | [08-02B-3 L1030](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF46 | 合法加速成功 | 实际成熟时刻更新，不自动收割 | [08-02B-3 L1031](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF47 | 尚处生长期 | `maturity_mode=null`，状态为 `growing` | [08-02B-3 L1032](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF48 | 玩家离线期间达到自然成熟 | 状态正确推导，不生成虚假成熟事件 | [08-02B-3 L1033](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF49 | 成熟但没有合法收割 | 状态为 `ready`，T05 保持未完成 | [08-02B-3 L1034](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF50 | 教学作物合法收割 | 正确关联 `HarvestResult` 和 `TaskComplete(T05)` | [08-02B-3 L1035](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF51 | 播种、加速和收割操作分别发生 | 三类有效操作时间互不重复计入 | [08-02B-3 L1036](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF52 | 已成熟未收割与最终已收割两种情况 | 两种等待时间口径正确区分 | [08-02B-3 L1037](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF53 | 成熟时离线、成熟时在线、成熟后回访 | 会话关联与回访字段正确 | [08-02B-3 L1038](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF54 | 迟到加速、收割或登录事件补入 | 新快照正确重算，旧快照可追溯 | [08-02B-3 L1039](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF55 | 未登记自由种植行为 | 资格校验失败，不生成非法轮次 | [08-02B-3 L1040](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF56 | 两个合法批次的 `natural_growth_seconds` 不同、播种时刻相同 | 分别得到按各自配置计算的自然成熟时刻；事实表与生成器使用同批次配置，口径一致 | [08-02B-3 L1041](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF57 | T04 已有合法 `PartyMatchEnd(completed)`、尚无 `TaskComplete(T04)` | `progress_ratio=1.00`，`task_status=in_progress`，完成时间与证据为 null，不计入正式完成分子；记录待补齐证据 | [08-02B-1 L752](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF58 | T05 已有合法教学小麦 `HarvestResult`、尚无 `TaskComplete(T05)` | 作物可为 `harvested`，`progress_ratio=1.00`，`task_status=in_progress`，完成时间与证据为 null，不计入正式完成分子；记录待补齐证据 | [08-02B-1 L753](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF59 | 作物成熟时玩家已经在线并完成收割，随后再次登录 | 该收割后的登录不得计入本轮作物成熟后、收割前的首次回访；若期间无其他合法新登录，两字段均为 `null` | [08-02B-3 L1042](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF60 | 外部钓鱼行为有可验证身份与成功失败结果，但缺少 `active_seconds` | 时间保持 null，不以 0 代替；保留质量记录并判断统计资格 | [08-02B-2 L950](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF61 | 某任务有实际发生但必要计时证据缺失的合法操作 | 完整 `task_active_seconds=null`，不能只累加已知秒数；可验证状态与进度保持原有判定 | [08-02B-1 L754](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF62 | 外部派对报名行为存在，但缺少报名时间证据 | 保留 null 与质量记录，不擅自填写 5 秒或 0 秒；明确统计资格 | [08-02B-2 L951](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF63 | 观察截止严格等于场次开场时刻 | 当前快照不得提前推导 `missed` | [08-02B-2 L952](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF64 | 开场判定已覆盖、处理范围有效、业务证据完整但无合法入场 | 当前快照正确推导 `missed` | [08-02B-2 L953](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF65 | 后续纳入发生时间位于开场时刻的合法迟到入场日志 | 新快照按真实事件时间重算，旧快照保持可追溯 | [08-02B-2 L954](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF66 | 同一批次、相同基础输入、有效事件、截止时间及派生规则重复计算 | 获得相同 `snapshot_id` 及相同事实结果；规范化算法版本和四类输入摘要均经校验 | [08-02B-1 L755](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF67 | 锁定批次内意外修改角色的 `persona_id` 或其他画像字段 | `role_profiles` 摘要不一致，报告完整性错误，不得正式发布分析结果 | [08-02B-1 L756](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF68 | 锁定批次内意外修改 `party_slots` 或 `party_instance_registry` | 对应摘要校验发现变化，防止污染入场、错过及派对事实关联 | [08-02B-1 L757](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) |
| BF69 | 观察截止超过开场、处理截止恰好等于开场 | 不推导 `missed`，保留 `registered` 和两个 null 标记 | [08-02B-2 L955](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF70 | 双截止超过开场，但当前合格已入库日志抽取不完整 | 不推导 `missed`，记录质量问题；全局不可靠时不得正式发布 | [08-02B-2 L956](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF71 | 相关入场关联或事件顺序异常未解决 | 不直接推导 `missed`，保留待核验状态 | [08-02B-2 L957](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF72 | 结构合法入场先收到，缺少合法成功报名 | 保留原始证据及质量记录，不生成正式参与事实，不计正式入场 | [08-02B-2 L958](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF73 | 后续补入原始发生时间早于入场的合法报名 | 新快照按完整关联资格生成事实并补算，旧快照不变 | [08-02B-2 L959](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF74 | 后续报名属其他场次或原始行为顺序非法 | 不错误关联，不生成无资格参与事实，保留质量异常 | [08-02B-2 L960](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) |
| BF75 | 自然成熟与合法新登录同秒 | 先成熟后处理同秒登录；满足资格时首次回访间隔为 0 秒 | [08-02B-3 L1043](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF76 | 观察截止恰好等于自然成熟时刻 | 不提前计入成熟，也不纳入同秒登录 | [08-02B-3 L1044](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF77 | 成功加速与新登录同秒 | 按合法 `event_seq` 和会话资格判断；不合法组合拒绝 | [08-02B-3 L1045](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |
| BF78 | 成熟前可确认离线，自然成熟与新登录同秒 | 离线成熟为 true，合法首次回访间隔为 0 秒 | [08-02B-3 L1046](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) |


### 11.1 L4字段与指标验收引用

L4F01—L4F75按第6章75字段原顺序核对类型、可空性、定义及正常/边界例；L4R01—L4R31按第7章31字段原顺序核对身份、签名、成员引用与分类空值；L4M01—L4M55按第8章55指标逐一验证实体、窗口、分子分母/样本、公式和证据。本轮未改变这些目录数量。所有案例仅定义，未执行SQL或业务测试。

### 11.2 V0.2定向验收案例

| 编号 | 适用指标/规则 | 场景 | 预期 |
|---|---|---|---|
| L4V2-POP-01 | generated_role_count / first_login_role_count / task_168h_eligible_count | 正常 | 3人含2人无行为→人口3 |
| L4V2-POP-02 | generated_role_count / first_login_role_count / task_168h_eligible_count | 空集合/零分母 | 合法空集合count=0 |
| L4V2-POP-03 | generated_role_count / first_login_role_count / task_168h_eligible_count | 观察不足 | 168h不足者不入资格计数；人口仍保留 |
| L4V2-POP-04 | generated_role_count / first_login_role_count / task_168h_eligible_count | 迟到补算 | 迟到首登新快照更新首登/168h锚点 |
| L4V2-POP-05 | generated_role_count / first_login_role_count / task_168h_eligible_count | 重复实体 | 重复角色主键报错；重复事件去重 |
| L4V2-POP-06 | generated_role_count / first_login_role_count / task_168h_eligible_count | 成员/证据失效 | sample文件失效拒绝发布 |
| L4V2-AVG-01 | avg_session_count | 正常 | 1、3次会话的2名首登角色→2 |
| L4V2-AVG-02 | avg_session_count | 空集合/零分母 | 无首登样本mean=null |
| L4V2-AVG-03 | avg_session_count | 观察不足 | 抽取不完整阻断，不给0 |
| L4V2-AVG-04 | avg_session_count | 迟到补算 | 迟到登录重算会话次数与样本 |
| L4V2-AVG-05 | avg_session_count | 重复实体 | 同session_id多事件只1次 |
| L4V2-AVG-06 | avg_session_count | 成员/证据失效 | sample行数与sample_count不符拒绝 |
| L4V2-CROSS-01 | cross_session_task_role_rate | 正常 | 窗口内2会话任务角色3/10→0.3 |
| L4V2-CROSS-02 | cross_session_task_role_rate | 空集合/零分母 | 分母0→null |
| L4V2-CROSS-03 | cross_session_task_role_rate | 观察不足 | 第二会话仅窗外不计分子 |
| L4V2-CROSS-04 | cross_session_task_role_rate | 迟到补算 | 迟到会话证据在新快照重算 |
| L4V2-CROSS-05 | cross_session_task_role_rate | 重复实体 | 同会话多事件不算多个会话 |
| L4V2-CROSS-06 | cross_session_task_role_rate | 成员/证据失效 | 分子文件含窗外角色拒绝 |
| L4V2-FUNNEL-01 | T01—T05漏斗与tutorial_fishing_catch_rate | 正常 | 10资格8开始6完成；0.8/0.75/0.6 |
| L4V2-FUNNEL-02 | T01—T05漏斗与tutorial_fishing_catch_rate | 空集合/零分母 | 各指标分母0→null |
| L4V2-FUNNEL-03 | T01—T05漏斗与tutorial_fishing_catch_rate | 观察不足 | 未完整168h角色排除 |
| L4V2-FUNNEL-04 | T01—T05漏斗与tutorial_fishing_catch_rate | 迟到补算 | 迟到TaskComplete新快照重算，不造完成 |
| L4V2-FUNNEL-05 | T01—T05漏斗与tutorial_fishing_catch_rate | 重复实体 | 同角色多进度/重复投递不多计 |
| L4V2-FUNNEL-06 | T01—T05漏斗与tutorial_fishing_catch_rate | 成员/证据失效 | 分子非分母子集拒绝 |
| L4V2-RET-01 | D1/D3/D7 | 正常 | 5整日合格2登录→0.4 |
| L4V2-RET-02 | D1/D3/D7 | 空集合/零分母 | 合格角色0→null |
| L4V2-RET-03 | D1/D3/D7 | 观察不足 | 满168h但未满D7整日不计D7分母 |
| L4V2-RET-04 | D1/D3/D7 | 迟到补算 | 迟到LoginRole更新新快照留存 |
| L4V2-RET-05 | D1/D3/D7 | 重复实体 | 一天多登录仍1角色 |
| L4V2-RET-06 | D1/D3/D7 | 成员/证据失效 | 回查漏首登筛选时拒绝 |
| L4V2-FISH-01 | tutorial_fishing_attempt_success_rate | 正常 | 5尝试3成功→0.6 |
| L4V2-FISH-02 | tutorial_fishing_attempt_success_rate | 空集合/零分母 | 尝试0→null |
| L4V2-FISH-03 | tutorial_fishing_attempt_success_rate | 观察不足 | 无完整168h不计正式样本 |
| L4V2-FISH-04 | tutorial_fishing_attempt_success_rate | 迟到补算 | 迟到合法尝试补入重算 |
| L4V2-FISH-05 | tutorial_fishing_attempt_success_rate | 重复实体 | 重复event_id一次；同键冲突拒绝 |
| L4V2-FISH-06 | tutorial_fishing_attempt_success_rate | 成员/证据失效 | 成员粒度被改成role拒绝 |
| L4V2-PARTY-01 | party_entry/missed/normal_completion/early_leave | 正常 | 80已判定60入场；50结束40completed |
| L4V2-PARTY-02 | party_entry/missed/normal_completion/early_leave | 空集合/零分母 | 已判定或结束分母0→null |
| L4V2-PARTY-03 | party_entry/missed/normal_completion/early_leave | 观察不足 | 未判定registered排除；缺end_event_id排除 |
| L4V2-PARTY-04 | party_entry/missed/normal_completion/early_leave | 迟到补算 | 迟到报名/入场按F01/F02重算旧快照保留 |
| L4V2-PARTY-05 | party_entry/missed/normal_completion/early_leave | 重复实体 | 同报名/参与键不得重复 |
| L4V2-PARTY-06 | party_entry/missed/normal_completion/early_leave | 成员/证据失效 | 引用失效或结算flag与end_reason冲突拒绝 |
| L4V2-CROP-01 | tutorial_crop_return/harvest_within_24h_rate | 正常 | 50合格离线成熟20回访→0.4 |
| L4V2-CROP-02 | tutorial_crop_return/harvest_within_24h_rate | 空集合/零分母 | 合格轮次0→null |
| L4V2-CROP-03 | tutorial_crop_return/harvest_within_24h_rate | 观察不足 | 仅2h观察不算24h失败 |
| L4V2-CROP-04 | tutorial_crop_return/harvest_within_24h_rate | 迟到补算 | 迟到加速/登录/收割新快照重算 |
| L4V2-CROP-05 | tutorial_crop_return/harvest_within_24h_rate | 重复实体 | 同轮次多证据不多计 |
| L4V2-CROP-06 | tutorial_crop_return/harvest_within_24h_rate | 成员/证据失效 | 轮次成员漏offline/窗口筛选拒绝 |
| L4V2-TIME-01 | 任务耗时及农场P50 | 正常 | 10、20、30秒→均值20/P50=20/P90=28 |
| L4V2-TIME-02 | 任务耗时及农场P50 | 空集合/零分母 | 无完整样本mean/quantile=null |
| L4V2-TIME-03 | 任务耗时及农场P50 | 观察不足 | 未完成/缺计时排除，不用部分耗时 |
| L4V2-TIME-04 | 任务耗时及农场P50 | 迟到补算 | 迟到真实结束重算样本与分位 |
| L4V2-TIME-05 | 任务耗时及农场P50 | 重复实体 | 同role_task或crop_cycle只一个样本 |
| L4V2-TIME-06 | 任务耗时及农场P50 | 成员/证据失效 | sample_value或哈希改动拒绝 |
| L4V2-BND-01 | 指标53/54 | 24h终点相等 | 成熟2026-11-03 19:00:00，O=P=2026-11-04 19:00:00，抽取/资格合格→完整覆盖[成熟,次日19:00)；终点事件不纳入。 |
| L4V2-BND-02 | 指标53/54 | 成熟时刻相等 | 成熟2026-11-03 19:00:00且O同刻→不计成熟，也不纳入同秒登录；不能与BND-01混淆。 |
| L4V2-BND-03 | 指标53 | 在线/离线差别 | 同样有成熟后新登录：matured_while_offline_flag=true入分母，false不适用，null列观察证据不足；不将null当false。 |
| L4V2-BND-04 | 指标53/F03 | 同秒成熟新登录 | 成熟前已证实离线，自然成熟和LoginRole.ts同秒，双截止均覆盖，收割尚未发生→离线成熟true、0秒回访可入分子。 |
| L4V2-ENC-01 | 所有指标 | 签名稳定 | 同filter对象键输入顺序不同→同签名；字符串1与数值1→不同；相同JSONL实体乱序输入→规范化后同文件。 |
| L4V2-ENC-02 | 所有指标 | 定义版本冲突 | 同metric_id/metric_version出现不同Hdef→阻断发布；不覆盖旧定义。 |
| L4V2-CFG-01 | 382路径 | 模块隔离 | T01.task_id与T02.task_id保留不同模块地址；合并覆盖被拒绝。 |
| L4V2-CFG-02 | 配置 | 分类校验 | 合法负模型系数、负噪声通过所属类型；非法概率>1、三角min>mode、模板权重与顺序错位拒绝。 |
| L4V2-CFG-03 | 配置 | 授权实验 | 未经批准覆盖任何路径拒绝；已批准成长实验使用新批次且生成/事实同配置；不默认批准改变300秒提示。 |

## 第 12 章：最终来源与设计变更清单

现行执行版本以 [执行映射](../../00_项目管理/00_现行规范执行映射_08-02B-4_P2-01_V1.0.md) 为准。历史文内旧版本提法不改变当前执行版本。下表为本次读入的原文件实际字节 SHA-256；文档内业务字段和 BF 定义均来自这些文件。

| 规范 | 版本 | 来源路径 | 字节数 | SHA-256 |
|---|---|---|---|---|
| 07-01 | V1.2 | [01_现行正式规范/01_公共规则/07-01_公共日志字段与全局关联规则_V1.2.md](../../01_现行正式规范/01_公共规则/07-01_公共日志字段与全局关联规则_V1.2.md) | 31201 | `075DCB4C748C5FA699226AFC507364F0B64C48B8F0612B1DA3FD2EAAC0BF0BC1` |
| 07-02 | V1.4 | [01_现行正式规范/01_公共规则/07-02_十类事件Schema与行为状态约束_V1.4.md](../../01_现行正式规范/01_公共规则/07-02_十类事件Schema与行为状态约束_V1.4.md) | 38754 | `5243F4852A37FE46441F5FDDC07BBFA6B05D3E2345C2D69DAC1844E2E866D4D8` |
| 07-03 | V1.2 | [01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md) | 54964 | `F30A7E3D1DF10AD5F979E3AFB29260B277A4B18EE489832F6DB68A18D82F4D05` |
| 07-04-01 | V1.1 | [01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md](../../01_现行正式规范/02_五阶段业务规则/07-04-01_全局任务状态机与T01六设施建设规则_V1.1.md) | 26345 | `1F1FFD0EF86B81107EB6AE5E76E0109C76EC14ED9EF396DF4BDF92A1FE7710B6` |
| 07-04-02 | V1.1 | [01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md](../../01_现行正式规范/02_五阶段业务规则/07-04-02_T02地心升级规则_V1.1.md) | 31814 | `25E272F2A060FDA38CA04BC649843C3F0DCA6B7FA59DFC8074CDA8D6ECD73843` |
| 07-04-03 | V1.1 | [01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md) | 37387 | `B1EA1FF40FE94416B1D1B8EA51BC169AD3A923A9AA82DC22CB5977B81E34A94E` |
| 07-04-04 | V1.2 | [01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md) | 40593 | `9378622B4C8FC8ECD713C8EB0E7B24BA90635019B4D7CD977BFBDF4999824941` |
| 07-04-05 | V1.2 | [01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md) | 45760 | `701E6C50CEE5540270934C083E7BEBF8E518C77E5505CEF35B63F1304C38DD2B` |
| 07-05 | V1.0 | [01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md) | 7277 | `4122AC9B4E2F15917C42027434626311ADAA1B83FEDF518495E8739EB0F71B66` |
| 08-01 | V1.0 | [02_第八轮_数据字典与分析指标/01_分阶段已确认/08-01_数据对象清单与表粒度关联设计_V1.0.md](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-01_数据对象清单与表粒度关联设计_V1.0.md) | 18630 | `3EA3461A1959D3E9DDA37D1C4735E1CBBB76039D3A21391A1A267B08FDEF3E25` |
| 08-02A | V1.1 | [02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md) | 24200 | `BD04E8EC0B1A7954F3F8630905E356E4D1692BED0686686611AF6DAF8F93C2F0` |
| 08-02B-1 | V1.3 | [02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md) | 25898 | `CD34453BB8F766EBC705449FC90CAC41DC8EA2B55195615B8D9C1F667EA21CB6` |
| 08-02B-2 | V1.3 | [02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md) | 39088 | `E4A3FA2B2BCA53E1EB411A40F9E056AE5FF74E8580D9E9C1D717239F7C87680C` |
| 08-02B-3 | V1.3 | [02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md) | 35456 | `5BFFE69E298DB4166F8D55AB008F10FD7A1E95AA19D6E1F0ECB5AB9CC4BE23A6` |

**继承与出版边界：**14份上游规范的字段、玩法、D01—D05、快照和BF01—BF78作为正式依据。已审核的F1—F5、R-DEN、C02-W01/Q01/M01/C01/L01、RC-S01及RC-P01均保留。出版版本只改变状态标识、正式定义登记和文件链接；不修改上游正文、计算口径或验收定义。

本次正式交付为本文件、老师版PDF和SQL验证手册。三份RC来源哈希、发布日期和输出哈希见[正式交付清单](00_08-02C_V1.0_正式交付清单.md)。SQL、数据生成器及自动化验收仍未执行。

## 第 13 章：V1.0指标定义正式登记

### 13.1 登记规则及真实出版边界

本章登记55项规范定义，版本均为V1.0。登记内容来自本文件第8章的审定条款，公式、资格、实体与窗口保持RC原意。以下定义JSON的内容实际存在于本文件，SHA-256由该内容的CJ02-1规范化UTF-8字节计算，未编造运行批次或生产计算记录。

每个定义由metric_id、metric_name、metric_version、window_id、canonicalization_version、逐项clauses及shared_contract_sha256组成。clauses保留对应指标的全部计算与验收说明；共有编码、成员、观察及发布条件由13.3的共享契约内容精确关联。共享契约不是新增核心业务对象或事实表字段。

提取时按CJ02-1编码：不含Markdown围栏、缩进或末尾换行；控制字符使用小写四位Unicode转义。定义不包含自身Hdef，避免循环。定义内容与共享契约须整体保存并分别验哈希，不允许只保留摘要。

运行时路径仍为analysis/metric_definitions/<metric_id>/V1.0/definition-<Hdef>.json，metric_definition_ref为该项目内相对路径加#sha256=<Hdef>。首次实现从本章提取精确内容；同一(metric_id,V1.0)已经存在时核对内容及摘要，一致复用，不同即冲突。路径为将来运行产物契约，出版时不伪称运行文件已生成。

版式、分页或非规范性说明变化不自动改写已登记定义。同一正式定义不能在V1.0登记第二个摘要；定义或共享契约变更须先确认并升版。成员、快照、批次配置和派生版本各自独立。

### 13.2 55项正式登记清单

| 序号 | metric_id | metric_version | window_id | 定义内容SHA-256 |
|---|---|---|---|---|
| 1 | generated_role_count | V1.0 | snapshot_asof | 165a7da70975a26726e42069c322cc1567a2c11686ab46b30eaeb8b643c0cbd4 |
| 2 | first_login_role_count | V1.0 | snapshot_asof | a5b8f2cc43130678e7db0ed432f6b8734c6c925df63594da1f17ed000b16b1ac |
| 3 | task_168h_eligible_count | V1.0 | task_168h | 8cc10403c5a79fa38ac5d99da452c8b47d80956855882b8871e21cd001924898 |
| 4 | avg_session_count | V1.0 | snapshot_asof | 732341bff2490dd00201c1e02dde7905ed295b43ab6c41f14fee22a97723d970 |
| 5 | cross_session_task_role_rate | V1.0 | task_168h | ede9d914d58e7975708a76dd80d934eeafed46b9440c759e5f2e65adf908e3b0 |
| 6 | cross_day_login_168h_rate | V1.0 | task_168h | 2b3c68c442c19cc691060eb78d9750b7484601faf4132b65751116a926c79132 |
| 7 | d1_retention_rate | V1.0 | cohort_d1 | d19850fc6576719a9780f4280084562913464b13935b3fd3968e00db919ecc7f |
| 8 | d3_retention_rate | V1.0 | cohort_d3 | 470c9c64cbf69b2eec02972ba0c096fe378bff75eedfedb8477cc9822ab33a3e |
| 9 | d7_retention_rate | V1.0 | cohort_d7 | f454fc8610645104092dc7fe29ca2c1c8dbf5e1ef04d895bb0a88424d3532365 |
| 10 | t01_start_rate_168h | V1.0 | task_168h | 87cbb435293ce278abe4eb0fdb018acefe3a7929a8f66d839d613b0c781de4f5 |
| 11 | t01_stage_completion_rate_168h | V1.0 | task_168h | dd932611ed02187120db3678373ed3658f88a9fc68b147e78155926f4b14804c |
| 12 | t01_adjacent_completion_rate_168h | V1.0 | task_168h | 1e436d70295882e3ac0fd5cd089e44b39151bb61bc7558e9ec2e6daacca4430a |
| 13 | t02_start_rate_168h | V1.0 | task_168h | 8ceeae9ecea6631cb5aa54e63042042b0a445418fe6b7148bae926433c5bec7f |
| 14 | t02_stage_completion_rate_168h | V1.0 | task_168h | 043922e9592a784e649b39cbe47163bb05ea76094c478ef23d4e0d009445653c |
| 15 | t02_adjacent_completion_rate_168h | V1.0 | task_168h | 4be211c3f5b34606213afb03f3029b9eae80d8c8491b3d73806ff651b951e9a0 |
| 16 | t03_start_rate_168h | V1.0 | task_168h | e805a7d60ab254d542126f4413bfecb1c046a8761199b48930e4917e694c1b67 |
| 17 | t03_stage_completion_rate_168h | V1.0 | task_168h | e031478b24006c942b28afd6b67463c02ca56b57efe83edceefe2488081592f6 |
| 18 | t03_adjacent_completion_rate_168h | V1.0 | task_168h | c0547031d981ee0c02e1004c91ab827eb836c3dbaae6e64f34e4b879e34ed0c6 |
| 19 | t04_start_rate_168h | V1.0 | task_168h | 4b41c1c2b4b6c110ff2a064428dcad70ab5dbec492beb6a201c51202c9d3fcf4 |
| 20 | t04_stage_completion_rate_168h | V1.0 | task_168h | 4073c008564335e05da6835d8a44aad32f99dfae0dad8e023cc4b6ef3581a2e6 |
| 21 | t04_adjacent_completion_rate_168h | V1.0 | task_168h | c86dc8f48d6653e2b7027a469bc7e277b152dfbf79dceca2f47e24450bac0000 |
| 22 | t05_start_rate_168h | V1.0 | task_168h | cae53b829324d46defcfac4fd4fd6935246e1c37ea1b639da9305a1e1cc9b7c2 |
| 23 | t05_stage_completion_rate_168h | V1.0 | task_168h | ff9799d614e2f2a23cd32d08f510f134be176fd42620568310d454a0d64f7875 |
| 24 | t05_adjacent_completion_rate_168h | V1.0 | task_168h | bc684c498651fb7ce27a347eb48ba005879731198d1b662c71b559faf2af516e |
| 25 | t01_avg_completed_active_seconds | V1.0 | task_168h | 0260813f75a0d6f12e51174b4dfeeeba7a798712a1b0d3c76816de437b89d9d0 |
| 26 | t01_p50_elapsed_seconds | V1.0 | task_168h | 9797ac792778fea9899ac30f3a27e2a56ab06931bdd2580c04cbc1a854280bfa |
| 27 | t01_p90_elapsed_seconds | V1.0 | task_168h | 7d74a806b1ae6604bf02c99e151ca4c0cebdc91c83e006a339ebb1811ce097f5 |
| 28 | t02_avg_completed_active_seconds | V1.0 | task_168h | 832dec1bbbc80b6f1a19928d4495e69a9cf50a3d9f5dcf770a6cb87954229a79 |
| 29 | t02_p50_elapsed_seconds | V1.0 | task_168h | f7e33a4d8d20b70af220def8ce361e1ee1bb6c0a1d394ebf6f4258d388198105 |
| 30 | t02_p90_elapsed_seconds | V1.0 | task_168h | 01ea3b567696e4c938d42a3e4652b3395a694bce74f162a108d399b35bcc31a3 |
| 31 | t03_avg_completed_active_seconds | V1.0 | task_168h | 3f76630a57ac43180fe56a88757dd0070d8b91d060ce669c6c599fd49b44af63 |
| 32 | t03_p50_elapsed_seconds | V1.0 | task_168h | 4d60681479790672ec70b3794c3239b610bd67daca3ed165d0d0b8d30738d1a9 |
| 33 | t03_p90_elapsed_seconds | V1.0 | task_168h | 02f99847b4115c9ec873c719723b7cd25990cff0abeb6de8bf767de7fc78c2e5 |
| 34 | t04_avg_completed_active_seconds | V1.0 | task_168h | cb1e085fdf1c0c9296d7ba685203f44595b003d8e241a4dba9323a725ffd0b43 |
| 35 | t04_p50_elapsed_seconds | V1.0 | task_168h | 280cb057977979f863b0d537ace77a19a7c4b5f789477789102c23041a972364 |
| 36 | t04_p90_elapsed_seconds | V1.0 | task_168h | 86d6d377993c733fd7a6415cbffbbe4c77a6b637219f4c3d7d7e5e5ddb14fa6e |
| 37 | t05_avg_completed_active_seconds | V1.0 | task_168h | 966f83f7175e599b55eb4c3d1141200140449967a2c7b7ea9f1b685b30ef7964 |
| 38 | t05_p50_elapsed_seconds | V1.0 | task_168h | bc3c28abef9659a023136251d0cae5becc23c5693508096de15687e5b31f768f |
| 39 | t05_p90_elapsed_seconds | V1.0 | task_168h | e187d20307e9ca21b4987026e81f0693f55e691faab08acce67d9979c1f39b40 |
| 40 | tutorial_fishing_first_attempt_success_rate | V1.0 | task_168h | 3172590d2ec8a72f7284e537916f8e240a2ba7223ea7a41606e68ec65297ee0d |
| 41 | tutorial_fishing_catch_rate | V1.0 | task_168h | f24a582b3a31e21dd7f7fdd16b4d3faefb082ed89ee0b8bfa39690f07bce4d1c |
| 42 | tutorial_fishing_attempt_success_rate | V1.0 | task_168h | c94b9031899ca15a6952631a167d98ed91195447028175b5bac0bd204471c750 |
| 43 | tutorial_return_after_catch_rate | V1.0 | task_168h | bdb33100f771ed913bd389e1360f7b3bd63fc14b40730f9982d5b5f23cebd6ee |
| 44 | free_fishing_participation_rate | V1.0 | task_168h | 70de3bfaa46392feae5b076f6b6a88d44d5cd3968a28d350ca5dc8eab665abfe |
| 45 | party_signup_rate | V1.0 | task_168h | f63ef2fa4656b1522bcf67e32ed1370f849abfe29b2634f66ce6378e7cccd9b5 |
| 46 | party_entry_rate | V1.0 | task_168h | faf74a31d5e487c1d006f1f7a50ab49dd14d417b45a54e77f1bb5cc5e815cbf0 |
| 47 | party_missed_rate | V1.0 | task_168h | e3f69339feff6d600b93c0292788ecf660ddd981f073c5514ea14667f3dced5f |
| 48 | party_normal_completion_rate | V1.0 | task_168h | 4fa37b297ffc4bee25325df2056a519b456d3d5106a2d3d6ad69850759e439e3 |
| 49 | party_early_leave_rate | V1.0 | task_168h | 08ee2d458fc06fe9d27adced7b0c8af9a178382b0a309a753874561ff4861150 |
| 50 | tutorial_crop_plant_rate | V1.0 | task_168h | 5344250f56d89b1cbbc75897b1f0bc7a94dc065a4c40dfba62b225d1bd2f01b1 |
| 51 | tutorial_crop_boost_rate | V1.0 | task_168h | 58ecfb55e58ddde45ee8d5519ea5595f63ba9a26309d754127d1af1df446a280 |
| 52 | tutorial_crop_natural_maturity_rate | V1.0 | task_168h | c92a6de2f0f5829273f8becc187a7fe500bb7bc181a72c72c85fb376b15260dd |
| 53 | tutorial_crop_return_within_24h_rate | V1.0 | maturity_24h | ed5457e64062f5eac0cdbd8efccf44360afba6a809340e745ef6783d99652515 |
| 54 | tutorial_crop_harvest_within_24h_rate | V1.0 | maturity_24h | f36175bdf4b2a540ef8572de8378e762c5f9692d2750b8f3a10984a37522879c |
| 55 | tutorial_crop_mature_to_harvest_p50 | V1.0 | task_168h | e9e4e31af38b728321f8980a4c37ef239dc4cbccde0443d21b8d0359b712759e |

### 13.3 共享规范化契约

共享契约SHA-256：a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031。

以下为共享契约完整CJ02-1内容；第7、9章提供便于阅读的正文。

```json
{"canonicalization_version":"CJ02-1","contract_version":"08-02C-V1.0","sections":{"7.32-7.38":"### 7.32 最小规范化编码〔C02-M01，已审核规则保留〕\u000a\u000a算法版本为 CJ02-1，所有哈希均 SHA-256 小写64位十六进制。输入为保留类型的 JSON，不允许 NaN、无穷、重复对象键或不成对代理字符。UTF-8 无 BOM；对象键按 Unicode 标量值字典序排序；字符串保持原始 Unicode 标量，不做大小写或空白合并；双引号/反斜线转义，控制字符用小写四位 \\u 编码，其余直接 UTF-8。普通数组保留业务顺序，只有明确“集合”的 in 值、group_by、事件ID列表按规范化值排序去重。\u000a\u000a整数为无前导0的十进制；有限小数用精确十进制展开指数、去无意义尾0，-0归0；不得用二进制浮点往返改变 int64 标识或原值。数值1与1.0归一，字符串\"1\"不归一。时间按 Asia/Shanghai 的 YYYY-MM-DD HH:mm:ss，日期为 YYYY-MM-DD。JSON无缩进、无多余空格、无末尾换行；JSONL每行该编码并以LF结束，空集合文件为零字节。规范化版本列入定义文件与任务技术元数据，不增加31字段。\u000a\u000a### 7.33 筛选与分组语法\u000a\u000afilter_json 是“完全限定字段名 → 操作对象”的映射；各字段、各操作之间均为 AND。允许 eq、in、gte、gt、lte、lt、is_null；禁止对同字段混用 eq 与范围，拒绝无法解释的组合。in 数组按类型敏感 CJ02-1 编码排序去重。可筛选 role_profiles 的正式字段、role_features.first_login_date；需要按实际行为分群时可明确使用 role_features.has_cross_session_task_flag、role_features.free_fishing_attempt_count，但其语义固定为 snapshot_asof，不能冒充168h行为。其他行为窗口筛选须写入对应指标定义并升版，不随意开放任意表达式。\u000a\u000a首版分组允许 role_profiles.persona_id、role_profiles.availability_profile_id、role_features.first_login_date、role_features.has_cross_session_task_flag。group_by 去重排序；group_key_json 键集合与其一致。原始 role_id 用于成员下钻，不以名字替代身份。批次、快照、指标资格和窗口固定为计算上下文，不可被 filter_json 覆盖。无首登角色在首登日期分群下保留 null 组；若筛选排除 null 则明确记录。\u000a\u000afilter_signature 的哈希输入为 {\"canonicalization_version\":\"CJ02-1\",\"filter\":filter_json}；group_by_signature 为 {\"canonicalization_version\":\"CJ02-1\",\"group_by\":[完全限定维度名]}，均经CJ02-1编码。\u000a\u000a### 7.34 指标定义与结果身份\u000a\u000a定义文件完整包含 metric_id、metric_version、window_id、窗口锚点/边界、组合资格、实体键、筛选/分组许可、分子分母或样本公式、null规则、时间证据、来源规格及CJ02-1版本。Hdef=SHA256(定义文件的CJ02-1字节)。本次正式指标定义版本为 V1.0；逐项规范化定义、内容SHA-256和登记规则见第13章。本次授权登记不改变任何指标公式。同一(metric_id,metric_version)在不可变定义登记记录中只能对应一个Hdef；重跑遇不同哈希拒绝。\u000a\u000a结果逻辑键仍为31字段中的八项：(batch_id,snapshot_id,metric_id,metric_version,window_id,filter_signature,group_by_signature,group_key_json)。Hresult 对含这八项、canonicalization_version及definition_sha256的规范化对象求SHA-256。computed_at不参与身份，重复计算的数值、成员及引用必须相同；计算时间可以不同；重复发布复用已有行并保留原computed_at，新一次运行时间记录在任务审计中，不覆盖旧行。不同快照通过snapshot_id分隔。\u000a\u000a### 7.35 成员文件及引用\u000a\u000a成员路径：\u000aanalysis/metric_members/b-<SHA256(batch_id的UTF8)>/s-<SHA256(snapshot_id的UTF8)>/<metric_id>/d-<Hdef>/r-<Hresult>/<set_kind>-<Hmembers>.jsonl\u000a\u000aset_kind 为 numerator、denominator 或 sample；Hmembers 为完整JSONL原始字节摘要，包含行尾LF。结果字段的引用格式为“该项目根目录相对路径#sha256=Hmembers”。路径使用/分隔，不允许绝对路径、..或符号链接逃出项目根；文件名和引用摘要必须相同。实际成员文件在后续实现时生成，本轮仅写契约。\u000a\u000a成员JSONL每行结构（技术产物，不是新增业务对象或事实字段）：\u000a\u000a```json\u000a{\u000a  \"batch_id\": \"baseline_001\",\u000a  \"snapshot_id\": \"snap-<合法快照摘要>\",\u000a  \"metric_id\": \"generated_role_count\",\u000a  \"metric_version\": \"V1.0\",\u000a  \"window_id\": \"snapshot_asof\",\u000a  \"set_kind\": \"sample\",\u000a  \"entity_grain\": \"role\",\u000a  \"entity_key\": {\"role_id\": 1000000001},\u000a  \"window\": {\"start_at\": null, \"end_at\": \"2026-11-10 00:00:00\"},\u000a  \"sample_value\": null,\u000a  \"evidence\": {\u000a    \"facts\": [],\u000a    \"event_ids\": [],\u000a    \"event_evidence_status\": \"no_behavior_event\",\u000a    \"input_refs\": [{\"object\":\"role_profiles\",\"key\":{\"batch_id\":\"baseline_001\",\"role_id\":1000000001}}]\u000a  }\u000a}\u000a```\u000a\u000a此示例是无行为人口成员，原始事件数组为空合法；不造event_id。行为成员的facts记录真实对象名及主键，event_ids只放已存在且通过双截止/业务验证的事件；状态用observed，缺事件的行为资格不得用no_behavior_event绕过。sample_value只在mean/quantile保存本行实际数值，count/ratio为null。window写本行实际时间范围；task_168h和maturity_24h按成员锚点展开。输入引用回连批次完整性清单、manifest及实际场景规则版本。\u000a\u000a| entity_grain | entity_key字段及排序 | 用途 |\u000a|---|---|---|\u000a| role | role_id 数值升序 | 人口、留存、漏斗、角色率 |\u000a| role_task | role_id数值、task_id字符串 | 任务耗时样本 |\u000a| fishing_attempt | event_id字符串 | 钓鱼尝试 |\u000a| party_registration | registration_event_id字符串 | 报名次数 |\u000a| party_session | role_id数值、party_instance_id字符串 | 派对参与 |\u000a| crop_cycle | role_id数值、crop_cycle_id字符串 | 作物轮次 |\u000a\u000a所有行包含同一batch/snapshot/metric/version/window/set上下文。按表中类型键排序去重；同键证据不一致则记录冲突并拒绝发布，不用“最后一行覆盖”。证据数组也排序去重，不改变原事件顺序事实；行为先后仍由原始ts/event_seq回查。不同实体不得压缩成role_id。\u000a\u000a### 7.36 行数、数值与引用校验\u000a\u000aratio：分子与分母各一文件，分子键集合为分母子集；行数分别等于numerator_value/denominator_value，sample_count=denominator_value，sample_members_ref=null。count：sample文件行数=sample_count=metric_value，两个比例值和引用为null；空文件产生0。mean/quantile：sample文件每行含合法sample_value，行数=sample_count；两个比例值/引用为null；空样本metric_value=null。eligible_entity_count是样本资格筛选后、剔除缺失计量证据前的实体数；ratio等于分母数，count等于样本数；mean/quantile可大于sample_count。excluded_incomplete_count对候选范围中因观察或必要证据不完整被排除的实体去重计数，明确不含因业务条件不适用或用户筛选被排除者。\u000a\u000a引用打不开、哈希不符、重复键、行数不符、指标/批次/快照上下文不符或重新筛选成员不一致，均阻止发布。合格空集合和质量失败不是同一结果。\u000a\u000a### 7.37 技术描述与幂等发布\u000a\u000a每个Hresult目录的result-context.json记录八项逻辑键、完整group_by数组、筛选表达、实际窗口/接收资格、Hdef、各成员ref/哈希/行数、批次基础输入摘要和CJ02-1版本；属于任务技术元数据，不新增核心对象或metric_results字段。先完整写入不可变成员文件并逐项验证，再发布metric_results行；失败不发布半成品。相同Hresult若已有内容则逐字节比对，相同复用，不同报冲突。旧快照文件永不覆盖；迟到纳入新快照重新计算成员与结果。\u000a\u000a### 7.38 示例与验收约束\u000a\u000a对象键输入顺序不同的同一filter必须同签名；字符串\"1\"与数值1必须不同；相同输入的JSONL文件顺序与哈希相同。空count文件合法且结果0；空ratio分母文件合法且值null；mean/quantile空sample文件值null。删除成员文件、改一字节、少一行或出现重复实体均触发发布阻断。运行时数据与SQL尚未执行，本节为正式可实施契约，运行验证仍须实际执行。","9":"## 第 9 章：统一时间、接收与质量规则\u000a\u000a### 9.1 Q(W)资格〔C02-Q01，已审核规则保留〕\u000a\u000a事件集合E固定为所属批次去重并校验后的事件：ts<observation_cutoff_at（O）且ingested_at<processing_cutoff_at（P）。原始事件ts/event_seq不因迟到而改变。对有界左闭右开窗口W=[a,b)，完整观察的规则为：\u000a\u000a1. a、b可由合法首登/成熟/自然日锚点确定且a<b，相关资格合法。\u000a2. O>=b；窗口内使用a<=event.ts<b。O=b已经覆盖整个W，终点事件本来就不属于W。\u000a3. P>=b为本轮最小接收范围条件；本次处理明确扫描当前接收区间ingested_at<P内全部已入库日志（含增量前缀已验证覆盖），不得只从部分分片或文件取样。\u000a4. source_extract_complete=true、基础输入摘要通过、相关事件身份/外键/顺序无未解决关键冲突。抽取故障影响全局时不发布分析快照；仅局部缺证据时按现行质量规则排除/阻断对应结果并记录原因。\u000a5. 该资格只描述当前P下已入库集合的完整性，不证明未来不再接收到ts落在W的迟到事件；未来纳入时生成可追溯新快照并重算。\u000a6. 快照人口计数验证role_profiles/manifest及配置，不以每角色存在events作为资格。snapshot_asof行为计数使用P>=O及当前E；没有合法首登的生成角色仍保留人口身份。\u000a\u000aP>=b是本版沿用的最小接收检查，不额外增加固定迟到宽限期。任务技术描述记录O、P、抽取范围/分片覆盖证明、source_extract_complete及相关质量结论；不新增任何事实字段。Q不成立但可确认未满窗者从分母排除；输入/抽取损坏不能以“未参与”代替。\u000a\u000a### 9.2 三种不可混同的边界\u000a\u000a- 自然成熟时刻t=O：因当前观察只包含t<O，不提前计成熟，也不纳入同秒LoginRole。\u000a- maturity_24h终点b=O：W=[t,b)完整覆盖；只要P>=b及其余资格通过，即可计24h指标。\u000a- T04场次开场t：F01仍要求O>t、P>t、合法报名/映射、完整抽取和无关键冲突；不能把此“点事件已跨过”的严格关系套到24h窗口终点。\u000a\u000aD7自然日为D0+7日00:00到D0+8日00:00；角色周一19:00首登时，168h终点是下周一19:00，而D7自然日结束是下周二00:00。两个资格独立计算。\u000a\u000a### 9.3 历史窗口与生命周期\u000a\u000a当前role_features多数累计值属于snapshot_asof。task_168h的任务跨会话、跨日、玩法参与必须从当前有效事件与事实时间字段重新筛选W，不能直接使用整个快照的跨会话/回访布尔值。任务会话数沿用B-1的生命周期涉及口径：在任务TaskStart至合法TaskComplete（未完成截到窗口末）内，以实际合法事件的session_id去重并截取W；同秒以event_seq判定。没有实际窗口内归属事件，不借窗口外会话凑数。\u000a\u000a派对报名率以signup_at锚定；入场/错过率以scheduled_start_at且报名也在W锚定；正常结算/提前离场率以实际ended_at并要求started_at在W。农场播种以planted_at，加速以机会开放及实际boost_used_at，成熟以effective_mature_at，收割以harvested_at；53/54明确组合task168资格与独立maturity24h行为窗。个体窗口不可改用统一日历周。\u000a\u000a### 9.4 时长、空值与聚合\u000a\u000a必要操作时间缺失不以0代替；完整总量不可只累计已知片段。count空集合为0；ratio零分母为null；mean/quantile空样本为null。0和false用于已确认零值/不成立，null逐字段区分不适用、未成熟/未完成、未具备资格或必要证据不足。质量阻断不发布正式数值。\u000a\u000a任务有效操作按07-05的四类来源逐片段去重；wait_segment.wait_seconds与派对参与时长单独计算。T03成功尝试与进度变化不重复计时；T05播种、收割不再用通用动作重复计时。完整任务elapsed_seconds必须有真实开始与完成；不使用elapsed_until_snapshot_seconds替代。Type7先将完整有效样本升序x[1..n]，h=1+(n-1)p，j=floor(h)，g=h-j，Qp=(1-g)xj+g*x(j+1)，端点按x1/xn；保留sample_count及排除记录。\u000a\u000a### 9.5 F01/F02/F03、输入完整性与迟到\u000a\u000aF01 missed仅为特定快照下有充分资格的派生状态；F02待关联入场保留原始证据和质量信息，不能伪造报名或正式参与，相关冲突未解不能直接missed。后续合法关联补齐后新快照重算，旧快照保留。\u000a\u000aF03自然成熟先按批次配置推导，再处理同秒玩家事件；成熟前可确认离线且同秒合法新登录，离线标记true和0秒回访可并存。加速成熟由实际ActionPerformed(use_acceleration)的event_seq决定；只凭时间相等不能称新回访。成熟后回访必须在实际收割之前，且收割操作开始>=effective_mature_at，boost_used_at<natural_mature_at。53指标额外要求matured_while_offline_flag=true，但不改其他事实字段的定义。\u000a\u000arole_profiles、scenario_configs、party_slots、party_instance_registry按批次规范化摘要锁定；分析前全部验证，连同有效事件摘要、双截止、派生规则及配置进入snapshot_id稳定身份。相同输入复现，迟到/截止/版本变化新快照；成员与结果按第7章不可变路径保留。\u000a\u000a\u000a### 9.6 可信发布校验入口〔RC-P01，本次定向补充〕\u000a\u000a本节明确执行责任与发布前置条件，不改变第9.1—9.5的窗口资格、现有字段、指标成员或空集合规则。校验器、抽取器、指标执行协调器与发布器是处理流程中的职责，可以位于同一个受控离线程序，不要求新增服务、核心数据对象或事实表字段。\u000a\u000a#### 9.6.1 参数信任边界\u000a\u000a用户界面、外部请求和手工配置只可提交请求的batch_id、snapshot_id以及已登记的指标、筛选和分组选择。请求身份只是查找条件，不能充当已验证的存在性证明。inputs_verified、source_extract_complete、scope_quality_ok、实际双截止及输入摘要只能由下述可信校验流程读取实际文件并产生。界面不得勾选通过、覆写为true、传入自造校验记录，或通过请求参数绕过失败状态。收到外部提供的上述校验状态或覆盖值应拒绝使用，不得把它们直接绑定到参考SQL。\u000a\u000a命名参数只是已验证执行上下文的适配形式。正式执行器不得提供绕开校验流程、直接接受任意同名参数的发布入口。校验结论必须绑定本次批次、快照、指标定义版本及哈希、window_id、规范化筛选与分组、实际输入摘要及双截止；不得复用其他快照、其他成员范围或输入变化之前的通过结论。\u000a\u000a#### 9.6.2 正式计算前的验证顺序\u000a\u000a1. **批次实际存在。**批次加载与完整性验证器从项目受控的批次输出中读取真实manifest及批次附属完整性清单，确认请求batch_id与内容一致，所需基础文件存在、可读、结构合法；禁止仅凭字符串、路径名、默认值或一张空视图声称批次存在。\u000a2. **快照实际存在且归属正确。**快照验证器读取真实快照附属元数据及对应已生成的数据产物，确认(batch_id,snapshot_id)匹配、七项元数据完整；请求快照不存在、属于其他批次或未通过快照自身校验时，立即阻断。不能因查询没有匹配行而当作合法空集合。\u000a3. **身份和双截止匹配。**从该快照读取observation_cutoff_at、processing_cutoff_at、derivation_version、source_events_sha256和可追溯的规则配置依据，按08-02B-1 V1.3的实际版本化算法复核snapshot_id；snapshot_created_at不加入身份。两截止与实际事件视图、事实产物及role_features的快照上下文一致，统一Asia/Shanghai。manifest中的截止是初始批次元数据，不强制迟到补算快照与初始截止相等；严禁只改SQL参数而继续使用旧snapshot_id。需要新的截止或事件集合时，先按既有规则形成并验证新快照。\u000a4. **基础输入及完整性元数据匹配。**按08-02A V1.1和08-02B-1 V1.3验证role_profiles、scenario_configs、party_slots、party_instance_registry四类规范化内容摘要、算法版本、实际规则/配置版本及其批次归属；核对规范化有效事件集合与source_events_sha256一致，事件集合采用ts<O、ingested_at<P及现行去重/校验规则。基础输入摘要或稳定组合摘要必须参与该快照身份。事实和特征产物必须由同一已验证输入、双截止和派生版本形成，不能混入其他快照的缓存或文件。\u000a5. **抽取范围和业务质量匹配。**抽取执行器依据本次处理任务实际扫描的文件/分片、接收范围覆盖证明及执行结果产生source_extract_complete。业务质量验证器对本指标所需实体及证据检查事件身份、主外键、会话、顺序、状态和既有资格，产生scope_quality_ok。它们均来自已有任务技术元数据与质量记录；仅有界面声明、文件非空或事件数量大于0不构成证明。抽取完整只覆盖当前已入库且符合接收截止的日志，不保证未来没有迟到。\u000a6. **建立只读执行上下文。**协调器仅在上述所需校验全部通过后绑定SQL参数，固定输入版本/摘要和查询范围，并使用同一上下文执行聚合、成员回查和第7章定义/成员引用核验。读取期间输入变化时，重新校验或拒绝发布，不沿用旧通过状态。执行前与发布前必须保证使用的是同一组已验证产物；发布器不能只相信SQL返回了一个数字。\u000a\u000a#### 9.6.3 状态的产生者、依据和消费方式\u000a\u000a| 状态或参数 | 唯一可信来源与职责 | 必须验证的依据 | 正式使用方式 |\u000a|---|---|---|---|\u000a| batch_id、snapshot_id | 批次/快照加载器解析实际产物后返回 | 请求身份确实存在且归属相同批次 | 用已解析身份绑定，不直接信任请求字符串 |\u000a| observation_cutoff_at、processing_cutoff_at | 快照验证器 | 七项快照元数据、身份、实际事件集合和派生产物一致 | 从同一快照绑定，不能由界面独立更改 |\u000a| inputs_verified | 批次与快照完整性验证器 | 9.6.2的存在性、身份、元数据、四类基础输入及有效事件摘要检查 | 所需检查全部通过才为1；缺失、未知或失败均不通过 |\u000a| source_extract_complete | 抽取执行器与完整性检查器 | 当前P范围的已入库日志扫描/分片覆盖及任务成功记录 | 行为指标据此使用现有Q(W)；不添加迟到宽限期 |\u000a| scope_quality_ok | 业务质量验证器 | 当前指标及筛选/窗口/分组范围的必要证据与关联质量 | 不能因丢弃冲突证据就强行置1；失败阻断对应结果 |\u000a| 指标/窗口/筛选/分组参数 | 定义加载器与协调器 | 第7章定义版本+SHA-256、参数枚举、规范化签名和许可范围 | 绑定同一结果身份与成员上下文；保留55项既有定义 |\u000a\u000a正常的未满观察窗、尚无行为或已定义为不适用的null，仍按既有资格/字段规则处理，不自动视为质量失败；反之，无法确认身份或输入可信度的失败不能伪装成“没有合格样本”。局部待关联/证据未齐仍遵守B-1/B-2/B-3的质量与事实生成规则，不因此增加任务状态或事实字段。\u000a\u000a人口指标也必须先确认真实批次与快照存在、归属和完整性正确，但生成角色成员仍来自role_profiles及批次依据，不要求每名角色都有events。已验证的空事件集合可以合法存在；不存在批次/快照与存在但合法空集合是两种不同情况。未参与其人口计算的行为资格不能被用于强制排除这些角色。\u000a\u000a#### 9.6.4 失败、发布与留痕\u000a\u000a任何必要校验失败、校验结论未知或上下文不匹配时，协调器不启动正式指标计算，发布器不写入正式metric_results或提交其成员引用。返回现有任务/质量流程的“未发布/校验失败”结果与具体原因；不得另造一条metric_value=0或null来占位，也不得让界面把无结果行自动补成已发布的0/null。\u000a\u000a参考SQL保留gate防御性过滤，但gate不是可信校验器的替代品。即使gate产生零行或数据库返回了空集合，仍由发布器检查校验上下文，不能把身份不存在或校验失败当作合法空样本。只有验证通过后确实为空的members，才执行原有count=0、ratio零分母=null、mean/quantile无样本=null规则。\u000a\u000a校验过程在已有任务元数据/质量记录中保留实际批次与快照、校验流程版本、输入/元数据摘要、双截止、指标范围、通过或失败结论及证据位置。以上为技术执行记录，不新增manifest、七项快照元数据、L3、role_features或metric_results字段；不改变第7章成员文件结构和签名输入。迟到日志进入新快照后重新产生校验结论，旧快照与旧成员文件保留。"},"spec_versions":{"07-01":"V1.2","07-02":"V1.4","07-03":"V1.2","07-04-01":"V1.1","07-04-02":"V1.1","07-04-03":"V1.1","07-04-04":"V1.2","07-04-05":"V1.2","07-05":"V1.0","08-01":"V1.0","08-02A":"V1.1","08-02B-1":"V1.3","08-02B-2":"V1.3","08-02B-3":"V1.3"}}
```

### 13.4 各项定义完整内容

#### 定义 01｜generated_role_count

SHA-256：165a7da70975a26726e42069c322cc1567a2c11686ab46b30eaeb8b643c0cbd4。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→role_profiles→manifest与批次配置；存在行为才附events。","业务问题":"该批快照纳入多少初始化角色？","具体公式":"`COUNT_DISTINCT(role_id)；合法空集合=0`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；计数样本角色。","分母/有效样本":"不适用；样本为通过批次基础输入校验的角色，应用同一附加筛选/分组。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"role_profiles与manifest/配置/输入摘要一致；人口无需events接收资格；若附加行为筛选则另验证其资格。","成员引用":"sample JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；无行为人口可到role_profiles/manifest/配置结束血缘，记录no_behavior_event。","正常案例":"3名角色，2名无events→3；sample文件3行。","正式 window_id":"`snapshot_asof`〔C02-W01，已审核规则保留〕。","真实字段与来源":"role_profiles.batch_id,role_id；manifest.batch_id及配置/批次输入摘要。正式依据：[08-02A](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02A_基础数据字段字典_V1.1.md)。","空集合、null及不完整观察":"合法校验后空集合metric_value=0，sample_count=0，value_status=ok；质量错误不发布零值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"count；count；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"所属批次已锁定role_profiles人口全集；不要求存在行为事件。","边界案例":"合法空筛选集合→0；无行为成员记录no_behavior_event，不伪造事件。","验收":"L4M01按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"generated_role_count","metric_name":"生成角色数","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"snapshot_asof"}
```

#### 定义 02｜first_login_role_count

SHA-256：a5b8f2cc43130678e7db0ed432f6b8734c6c925df63594da1f17ed000b16b1ac。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"多少生成角色实际首次登录？","具体公式":"`COUNT_DISTINCT(role_id WHERE 合法首登已纳入)；空集合=0`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；首登去重角色集合。","分母/有效样本":"不适用；样本为当前快照有合法首次LoginRole的角色。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；无行为人口可到role_profiles/manifest/配置结束血缘，记录no_behavior_event。","正常案例":"同角色重复投递首登只计1。","正式 window_id":"`snapshot_asof`〔C02-W01，已审核规则保留〕。","真实字段与来源":"role_features.first_login_observed_flag,first_login_event_id；session_facts.login_event_id；events.event_id,ts,event_seq,ingested_at。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"合法校验后空集合metric_value=0，sample_count=0，value_status=ok；质量错误不发布零值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"count；count；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"所属批次开始至 observation_cutoff_at 的当前快照（无另设下界）；事件双截止与Q(snapshot_asof)成立。","边界案例":"已完整抽取但无首登→0；抽取故障不能发布0。","验收":"L4M02按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"first_login_role_count","metric_name":"已合法首登角色数","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"snapshot_asof"}
```

#### 定义 03｜task_168h_eligible_count

SHA-256：8cc10403c5a79fa38ac5d99da452c8b47d80956855882b8871e21cd001924898。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"多少首登角色具备完整任务窗口？","具体公式":"`COUNT_DISTINCT(Q(W)合格role_id)；合法空集合=0`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；168h资格角色。","分母/有效样本":"不适用；样本为存在合法首登且Q(W)完整的角色。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；无行为人口可到role_profiles/manifest/配置结束血缘，记录no_behavior_event。","正常案例":"3人中2人完整168h→2。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"role_features.first_login_at,task_168h_end_at,task_168h_eligible_flag；快照双截止和质量记录。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"合法校验后空集合metric_value=0，sample_count=0，value_status=ok；质量错误不发布零值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"count；count；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"无人已满168h且抽取正常→0；观察不足者不假定未完成。","验收":"L4M03按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"task_168h_eligible_count","metric_name":"168 小时任务观察合格角色数","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 04｜avg_session_count

SHA-256：732341bff2490dd00201c1e02dde7905ed295b43ab6c41f14fee22a97723d970。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"统计人群平均有多少次合法会话？","具体公式":"`SUM(各首登角色合法会话数)/首登样本角色数；无样本null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=该角色合法session_id去重数。","分母/有效样本":"不适用比例分母；有效样本为当前快照已观察合法首登的角色，每角色一个合法会话次数值。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"2名首登角色会话数1、3→均值2；未首登角色不入样本。","正式 window_id":"`snapshot_asof`〔C02-W01，已审核规则保留〕。","真实字段与来源":"role_features.first_login_observed_flag；session_facts.role_id,session_id,login_event_id,login_at。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"mean；count；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"所属批次开始至 observation_cutoff_at 的当前快照（无另设下界）；事件双截止与Q(snapshot_asof)成立。","边界案例":"合法首登角色0人→null/no_valid_sample；同一会话多事件不多计。","验收":"L4M04按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"avg_session_count","metric_name":"平均合法会话数","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"snapshot_asof"}
```

#### 定义 05｜cross_session_task_role_rate

SHA-256：ede9d914d58e7975708a76dd80d934eeafed46b9440c759e5f2e65adf908e3b0。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"多少角色的主线生命周期跨越多个会话？","具体公式":"`COUNT_DISTINCT(窗口内某任务涉及>=2合法会话的role_id)/COUNT_DISTINCT(Q(W)角色)`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中至少一项主线任务在W内按B-1生命周期规则有>=2个合法会话归属的角色。","分母/有效样本":"完整观察首登后168h、Q(W)合格的角色。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"截取任务生命周期与W交集，按真实ts/event_seq纳入会话事件后重算；沿用B-1会话涉及口径，不要求每会话直接推进，但须有窗口内合法事件证明归属。禁用整个快照的has_cross_session_task_flag代替。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名合格角色中3人在W内任务涉及2次会话→0.3。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,started_at,start_event_id,completed_at,complete_event_id；events.ts,event_seq,session_id；session_facts.session_id,login_event_id。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"第二会话只在W结束后出现→该角色不进分子。","验收":"L4M05按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"cross_session_task_role_rate","metric_name":"跨会话任务角色比例","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 06｜cross_day_login_168h_rate

SHA-256：2b3c68c442c19cc691060eb78d9750b7484601faf4132b65751116a926c79132。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完整任务窗内有多少角色跨自然日再次登录？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中W内至少一次合法LoginRole的北京时间日期严格晚于首登日期的角色。","分母/有效样本":"Q(W)完整角色。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10人中4人在W内另一天登录→0.4。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"session_facts.login_at,login_date,login_event_id；role_features.first_login_date。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"W外跨日登录不计，当前快照cross_day_return_flag不能直接替代。","验收":"L4M06按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"cross_day_login_168h_rate","metric_name":"首登后 168 小时跨日登录率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 07｜d1_retention_rate

SHA-256：d19850fc6576719a9780f4280084562913464b13935b3fd3968e00db919ecc7f。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"首登后第 1 个自然日有多少合格角色再次合法登录？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中该自然日内至少一次合法新LoginRole的角色。","分母/有效样本":"存在合法首登且该D1自然日Q(W)完整的角色。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"5名整日合格角色中2名登录→0.4。","正式 window_id":"`cohort_d1`〔C02-W01，已审核规则保留〕。","真实字段与来源":"role_features.first_login_date,d1_eligible_flag,d1_returned_flag；session_facts.login_at,login_event_id。正式依据：[07-03 §15](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[DATE(first_login_at)+1自然日00:00,DATE(first_login_at)+2自然日00:00)，Asia/Shanghai；Q(W)完整。","边界案例":"截止在当日23:59未满整日→排除；截止恰次日00:00可完整覆盖。","验收":"L4M07按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"d1_retention_rate","metric_name":"D1自然日留存率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"cohort_d1"}
```

#### 定义 08｜d3_retention_rate

SHA-256：470c9c64cbf69b2eec02972ba0c096fe378bff75eedfedb8477cc9822ab33a3e。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"首登后第 3 个自然日有多少合格角色再次合法登录？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中该自然日内至少一次合法新LoginRole的角色。","分母/有效样本":"存在合法首登且该D3自然日Q(W)完整的角色。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"5名整日合格角色中2名登录→0.4。","正式 window_id":"`cohort_d3`〔C02-W01，已审核规则保留〕。","真实字段与来源":"role_features.first_login_date,d3_eligible_flag,d3_returned_flag；session_facts.login_at,login_event_id。正式依据：[07-03 §15](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[DATE(first_login_at)+3自然日00:00,DATE(first_login_at)+4自然日00:00)，Asia/Shanghai；Q(W)完整。","边界案例":"截止在当日23:59未满整日→排除；截止恰次日00:00可完整覆盖。","验收":"L4M08按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"d3_retention_rate","metric_name":"D3自然日留存率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"cohort_d3"}
```

#### 定义 09｜d7_retention_rate

SHA-256：f454fc8610645104092dc7fe29ca2c1c8dbf5e1ef04d895bb0a88424d3532365。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"首登后第 7 个自然日有多少合格角色再次合法登录？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中该自然日内至少一次合法新LoginRole的角色。","分母/有效样本":"存在合法首登且该D7自然日Q(W)完整的角色。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"5名整日合格角色中2名登录→0.4。","正式 window_id":"`cohort_d7`〔C02-W01，已审核规则保留〕。","真实字段与来源":"role_features.first_login_date,d7_eligible_flag,d7_returned_flag；session_facts.login_at,login_event_id。正式依据：[07-03 §15](../../01_现行正式规范/01_公共规则/07-03_角色画像与动态行为生成规则_V1.2.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[DATE(first_login_at)+7自然日00:00,DATE(first_login_at)+8自然日00:00)，Asia/Shanghai；Q(W)完整。","边界案例":"D7自然日结束可晚于首登+168h；满168h不代表D7完整。","验收":"L4M09按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"d7_retention_rate","metric_name":"D7自然日留存率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"cohort_d7"}
```

#### 定义 10｜t01_start_rate_168h

SHA-256：87cbb435293ce278abe4eb0fdb018acefe3a7929a8f66d839d613b0c781de4f5。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合格候选中多少人合法开始 T01？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T01合法TaskStart发生在W的角色","分母/有效样本":"Q(W)完整首登角色","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名资格角色中8名开始T01→0.8。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,started_at,start_event_id；前置任务completed_at,complete_event_id；events.ts,event_seq。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"仅到达前任务但未合法完成，不进后阶段分母。","验收":"L4M10按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t01_start_rate_168h","metric_name":"T01 168 小时阶段开始率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 11｜t01_stage_completion_rate_168h

SHA-256：dd932611ed02187120db3678373ed3658f88a9fc68b147e78155926f4b14804c。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合法开始 T01 的人中多少人在窗口内正式完成？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T01合法TaskStart与TaskComplete均在W且状态机校验通过的角色","分母/有效样本":"Q(W)完整首登角色，且T01已在W合法开始。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"8名合法开始中6名在W完成→0.75。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.started_at,completed_at,start_event_id,complete_event_id,task_status。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"progress_ratio=1但TaskComplete未进入快照仍不计完成。","验收":"L4M11按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t01_stage_completion_rate_168h","metric_name":"T01 168 小时阶段内完成率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 12｜t01_adjacent_completion_rate_168h

SHA-256：1e436d70295882e3ac0fd5cd089e44b39151bb61bc7558e9ec2e6daacca4430a。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合格候选中多少人正式完成 T01？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T01合法TaskStart与TaskComplete均在W且状态机校验通过的角色","分母/有效样本":"Q(W)完整首登角色","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名相邻资格角色中6名完成→0.6。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"前置/当前task_facts.completed_at,complete_event_id；当前started_at,start_event_id。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"完成事件位于W右端点，不纳入此168h转化。","验收":"L4M12按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t01_adjacent_completion_rate_168h","metric_name":"T01 168 小时相邻完成转化率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 13｜t02_start_rate_168h

SHA-256：8ceeae9ecea6631cb5aa54e63042042b0a445418fe6b7148bae926433c5bec7f。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合格候选中多少人合法开始 T02？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T02合法TaskStart发生在W的角色","分母/有效样本":"Q(W)完整且前置T01有合法TaskComplete、完成时刻位于W的角色","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名资格角色中8名开始T02→0.8。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,started_at,start_event_id；前置任务completed_at,complete_event_id；events.ts,event_seq。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"仅到达前任务但未合法完成，不进后阶段分母。","验收":"L4M13按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t02_start_rate_168h","metric_name":"T02 168 小时阶段开始率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 14｜t02_stage_completion_rate_168h

SHA-256：043922e9592a784e649b39cbe47163bb05ea76094c478ef23d4e0d009445653c。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合法开始 T02 的人中多少人在窗口内正式完成？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T02合法TaskStart与TaskComplete均在W且状态机校验通过的角色","分母/有效样本":"Q(W)完整且前置T01有合法TaskComplete、完成时刻位于W的角色，且T02已在W合法开始。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"8名合法开始中6名在W完成→0.75。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.started_at,completed_at,start_event_id,complete_event_id,task_status。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"progress_ratio=1但TaskComplete未进入快照仍不计完成。","验收":"L4M14按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t02_stage_completion_rate_168h","metric_name":"T02 168 小时阶段内完成率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 15｜t02_adjacent_completion_rate_168h

SHA-256：4be211c3f5b34606213afb03f3029b9eae80d8c8491b3d73806ff651b951e9a0。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合格候选中多少人正式完成 T02？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T02合法TaskStart与TaskComplete均在W且状态机校验通过的角色","分母/有效样本":"Q(W)完整且前置T01有合法TaskComplete、完成时刻位于W的角色","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名相邻资格角色中6名完成→0.6。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"前置/当前task_facts.completed_at,complete_event_id；当前started_at,start_event_id。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"完成事件位于W右端点，不纳入此168h转化。","验收":"L4M15按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t02_adjacent_completion_rate_168h","metric_name":"T02 168 小时相邻完成转化率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 16｜t03_start_rate_168h

SHA-256：e805a7d60ab254d542126f4413bfecb1c046a8761199b48930e4917e694c1b67。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合格候选中多少人合法开始 T03？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T03合法TaskStart发生在W的角色","分母/有效样本":"Q(W)完整且前置T02有合法TaskComplete、完成时刻位于W的角色","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名资格角色中8名开始T03→0.8。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,started_at,start_event_id；前置任务completed_at,complete_event_id；events.ts,event_seq。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"仅到达前任务但未合法完成，不进后阶段分母。","验收":"L4M16按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t03_start_rate_168h","metric_name":"T03 168 小时阶段开始率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 17｜t03_stage_completion_rate_168h

SHA-256：e031478b24006c942b28afd6b67463c02ca56b57efe83edceefe2488081592f6。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合法开始 T03 的人中多少人在窗口内正式完成？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T03合法TaskStart与TaskComplete均在W且状态机校验通过的角色","分母/有效样本":"Q(W)完整且前置T02有合法TaskComplete、完成时刻位于W的角色，且T03已在W合法开始。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"8名合法开始中6名在W完成→0.75。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.started_at,completed_at,start_event_id,complete_event_id,task_status。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"progress_ratio=1但TaskComplete未进入快照仍不计完成。","验收":"L4M17按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t03_stage_completion_rate_168h","metric_name":"T03 168 小时阶段内完成率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 18｜t03_adjacent_completion_rate_168h

SHA-256：c0547031d981ee0c02e1004c91ab827eb836c3dbaae6e64f34e4b879e34ed0c6。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合格候选中多少人正式完成 T03？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T03合法TaskStart与TaskComplete均在W且状态机校验通过的角色","分母/有效样本":"Q(W)完整且前置T02有合法TaskComplete、完成时刻位于W的角色","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名相邻资格角色中6名完成→0.6。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"前置/当前task_facts.completed_at,complete_event_id；当前started_at,start_event_id。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"完成事件位于W右端点，不纳入此168h转化。","验收":"L4M18按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t03_adjacent_completion_rate_168h","metric_name":"T03 168 小时相邻完成转化率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 19｜t04_start_rate_168h

SHA-256：4b41c1c2b4b6c110ff2a064428dcad70ab5dbec492beb6a201c51202c9d3fcf4。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合格候选中多少人合法开始 T04？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T04合法TaskStart发生在W的角色","分母/有效样本":"Q(W)完整且前置T03有合法TaskComplete、完成时刻位于W的角色","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名资格角色中8名开始T04→0.8。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,started_at,start_event_id；前置任务completed_at,complete_event_id；events.ts,event_seq。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"仅到达前任务但未合法完成，不进后阶段分母。","验收":"L4M19按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t04_start_rate_168h","metric_name":"T04 168 小时阶段开始率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 20｜t04_stage_completion_rate_168h

SHA-256：4073c008564335e05da6835d8a44aad32f99dfae0dad8e023cc4b6ef3581a2e6。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合法开始 T04 的人中多少人在窗口内正式完成？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T04合法TaskStart与TaskComplete均在W且状态机校验通过的角色","分母/有效样本":"Q(W)完整且前置T03有合法TaskComplete、完成时刻位于W的角色，且T04已在W合法开始。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"8名合法开始中6名在W完成→0.75。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.started_at,completed_at,start_event_id,complete_event_id,task_status。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"progress_ratio=1但TaskComplete未进入快照仍不计完成。","验收":"L4M20按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t04_stage_completion_rate_168h","metric_name":"T04 168 小时阶段内完成率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 21｜t04_adjacent_completion_rate_168h

SHA-256：c86dc8f48d6653e2b7027a469bc7e277b152dfbf79dceca2f47e24450bac0000。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合格候选中多少人正式完成 T04？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T04合法TaskStart与TaskComplete均在W且状态机校验通过的角色","分母/有效样本":"Q(W)完整且前置T03有合法TaskComplete、完成时刻位于W的角色","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名相邻资格角色中6名完成→0.6。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"前置/当前task_facts.completed_at,complete_event_id；当前started_at,start_event_id。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"完成事件位于W右端点，不纳入此168h转化。","验收":"L4M21按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t04_adjacent_completion_rate_168h","metric_name":"T04 168 小时相邻完成转化率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 22｜t05_start_rate_168h

SHA-256：cae53b829324d46defcfac4fd4fd6935246e1c37ea1b639da9305a1e1cc9b7c2。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合格候选中多少人合法开始 T05？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T05合法TaskStart发生在W的角色","分母/有效样本":"Q(W)完整且前置T04有合法TaskComplete、完成时刻位于W的角色","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名资格角色中8名开始T05→0.8。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,started_at,start_event_id；前置任务completed_at,complete_event_id；events.ts,event_seq。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"仅到达前任务但未合法完成，不进后阶段分母。","验收":"L4M22按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t05_start_rate_168h","metric_name":"T05 168 小时阶段开始率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 23｜t05_stage_completion_rate_168h

SHA-256：ff9799d614e2f2a23cd32d08f510f134be176fd42620568310d454a0d64f7875。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合法开始 T05 的人中多少人在窗口内正式完成？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T05合法TaskStart与TaskComplete均在W且状态机校验通过的角色","分母/有效样本":"Q(W)完整且前置T04有合法TaskComplete、完成时刻位于W的角色，且T05已在W合法开始。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"8名合法开始中6名在W完成→0.75。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.started_at,completed_at,start_event_id,complete_event_id,task_status。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"progress_ratio=1但TaskComplete未进入快照仍不计完成。","验收":"L4M23按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t05_stage_completion_rate_168h","metric_name":"T05 168 小时阶段内完成率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 24｜t05_adjacent_completion_rate_168h

SHA-256：bc684c498651fb7ce27a347eb48ba005879731198d1b662c71b559faf2af516e。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合格候选中多少人正式完成 T05？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"其中T05合法TaskStart与TaskComplete均在W且状态机校验通过的角色","分母/有效样本":"Q(W)完整且前置T04有合法TaskComplete、完成时刻位于W的角色","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名相邻资格角色中6名完成→0.6。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"前置/当前task_facts.completed_at,complete_event_id；当前started_at,start_event_id。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"完成事件位于W右端点，不纳入此168h转化。","验收":"L4M24按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t05_adjacent_completion_rate_168h","metric_name":"T05 168 小时相邻完成转化率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 25｜t01_avg_completed_active_seconds

SHA-256：0260813f75a0d6f12e51174b4dfeeeba7a798712a1b0d3c76816de437b89d9d0。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T01 的有效样本平均实际操作多久？","具体公式":"`SUM(sample_value)/n；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.task_active_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T01合法开始及完成均在W、task_active_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"有效样本10、20、30秒→均值20。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,task_active_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"mean；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M25按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t01_avg_completed_active_seconds","metric_name":"T01 已完成任务平均有效操作秒数","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 26｜t01_p50_elapsed_seconds

SHA-256：9797ac792778fea9899ac30f3a27e2a56ab06931bdd2580c04cbc1a854280bfa。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T01 的完整自然经过时间在 P50 处是多少？","具体公式":"`Type7(sample_value,p=0.5)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.elapsed_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T01合法开始及完成均在W、elapsed_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10、20、30秒→P50=20。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M26按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t01_p50_elapsed_seconds","metric_name":"T01 完整经过时间 P50","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 27｜t01_p90_elapsed_seconds

SHA-256：7d74a806b1ae6604bf02c99e151ca4c0cebdc91c83e006a339ebb1811ce097f5。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T01 的完整自然经过时间在 P90 处是多少？","具体公式":"`Type7(sample_value,p=0.9)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.elapsed_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T01合法开始及完成均在W、elapsed_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10、20、30秒→P90=28。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M27按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t01_p90_elapsed_seconds","metric_name":"T01 完整经过时间 P90","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 28｜t02_avg_completed_active_seconds

SHA-256：832dec1bbbc80b6f1a19928d4495e69a9cf50a3d9f5dcf770a6cb87954229a79。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T02 的有效样本平均实际操作多久？","具体公式":"`SUM(sample_value)/n；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.task_active_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T02合法开始及完成均在W、task_active_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"有效样本10、20、30秒→均值20。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,task_active_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"mean；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M28按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t02_avg_completed_active_seconds","metric_name":"T02 已完成任务平均有效操作秒数","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 29｜t02_p50_elapsed_seconds

SHA-256：f7e33a4d8d20b70af220def8ce361e1ee1bb6c0a1d394ebf6f4258d388198105。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T02 的完整自然经过时间在 P50 处是多少？","具体公式":"`Type7(sample_value,p=0.5)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.elapsed_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T02合法开始及完成均在W、elapsed_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10、20、30秒→P50=20。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M29按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t02_p50_elapsed_seconds","metric_name":"T02 完整经过时间 P50","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 30｜t02_p90_elapsed_seconds

SHA-256：01ea3b567696e4c938d42a3e4652b3395a694bce74f162a108d399b35bcc31a3。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T02 的完整自然经过时间在 P90 处是多少？","具体公式":"`Type7(sample_value,p=0.9)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.elapsed_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T02合法开始及完成均在W、elapsed_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10、20、30秒→P90=28。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M30按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t02_p90_elapsed_seconds","metric_name":"T02 完整经过时间 P90","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 31｜t03_avg_completed_active_seconds

SHA-256：3f76630a57ac43180fe56a88757dd0070d8b91d060ce669c6c599fd49b44af63。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T03 的有效样本平均实际操作多久？","具体公式":"`SUM(sample_value)/n；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.task_active_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T03合法开始及完成均在W、task_active_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"有效样本10、20、30秒→均值20。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,task_active_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"mean；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M31按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t03_avg_completed_active_seconds","metric_name":"T03 已完成任务平均有效操作秒数","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 32｜t03_p50_elapsed_seconds

SHA-256：4d60681479790672ec70b3794c3239b610bd67daca3ed165d0d0b8d30738d1a9。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T03 的完整自然经过时间在 P50 处是多少？","具体公式":"`Type7(sample_value,p=0.5)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.elapsed_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T03合法开始及完成均在W、elapsed_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10、20、30秒→P50=20。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M32按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t03_p50_elapsed_seconds","metric_name":"T03 完整经过时间 P50","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 33｜t03_p90_elapsed_seconds

SHA-256：02f99847b4115c9ec873c719723b7cd25990cff0abeb6de8bf767de7fc78c2e5。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T03 的完整自然经过时间在 P90 处是多少？","具体公式":"`Type7(sample_value,p=0.9)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.elapsed_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T03合法开始及完成均在W、elapsed_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10、20、30秒→P90=28。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M33按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t03_p90_elapsed_seconds","metric_name":"T03 完整经过时间 P90","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 34｜t04_avg_completed_active_seconds

SHA-256：cb1e085fdf1c0c9296d7ba685203f44595b003d8e241a4dba9323a725ffd0b43。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T04 的有效样本平均实际操作多久？","具体公式":"`SUM(sample_value)/n；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.task_active_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T04合法开始及完成均在W、task_active_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"有效样本10、20、30秒→均值20。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,task_active_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"mean；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M34按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t04_avg_completed_active_seconds","metric_name":"T04 已完成任务平均有效操作秒数","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 35｜t04_p50_elapsed_seconds

SHA-256：280cb057977979f863b0d537ace77a19a7c4b5f789477789102c23041a972364。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T04 的完整自然经过时间在 P50 处是多少？","具体公式":"`Type7(sample_value,p=0.5)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.elapsed_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T04合法开始及完成均在W、elapsed_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10、20、30秒→P50=20。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M35按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t04_p50_elapsed_seconds","metric_name":"T04 完整经过时间 P50","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 36｜t04_p90_elapsed_seconds

SHA-256：86d6d377993c733fd7a6415cbffbbe4c77a6b637219f4c3d7d7e5e5ddb14fa6e。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T04 的完整自然经过时间在 P90 处是多少？","具体公式":"`Type7(sample_value,p=0.9)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.elapsed_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T04合法开始及完成均在W、elapsed_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10、20、30秒→P90=28。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M36按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t04_p90_elapsed_seconds","metric_name":"T04 完整经过时间 P90","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 37｜t05_avg_completed_active_seconds

SHA-256：966f83f7175e599b55eb4c3d1141200140449967a2c7b7ea9f1b685b30ef7964。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T05 的有效样本平均实际操作多久？","具体公式":"`SUM(sample_value)/n；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.task_active_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T05合法开始及完成均在W、task_active_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"有效样本10、20、30秒→均值20。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,task_active_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"mean；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M37按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t05_avg_completed_active_seconds","metric_name":"T05 已完成任务平均有效操作秒数","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 38｜t05_p50_elapsed_seconds

SHA-256：bc3c28abef9659a023136251d0cae5becc23c5693508096de15687e5b31f768f。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T05 的完整自然经过时间在 P50 处是多少？","具体公式":"`Type7(sample_value,p=0.5)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.elapsed_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T05合法开始及完成均在W、elapsed_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10、20、30秒→P50=20。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M38按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t05_p50_elapsed_seconds","metric_name":"T05 完整经过时间 P50","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 39｜t05_p90_elapsed_seconds

SHA-256：e187d20307e9ca21b4987026e81f0693f55e691faab08acce67d9979c1f39b40。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完成 T05 的完整自然经过时间在 P90 处是多少？","具体公式":"`Type7(sample_value,p=0.9)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=task_facts.elapsed_seconds","分母/有效样本":"不适用比例分母；样本为Q(W)完整、T05合法开始及完成均在W、elapsed_seconds必要证据完整的任务。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role_task的`role_id,task_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=role_task，entity_key含role_id,task_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10、20、30秒→P90=28。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.task_id,task_status,started_at,completed_at,start_event_id,complete_event_id,elapsed_seconds；原始计时证据。正式依据：[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)；[08-02B-1](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-1_会话与任务事实表及分析快照规则_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"quantile；seconds；role_task；成员唯一键 `role_id,task_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未完成或必要计时缺失排除，不用elapsed_until_snapshot_seconds或部分操作和替代。","验收":"L4M39按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"t05_p90_elapsed_seconds","metric_name":"T05 完整经过时间 P90","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 40｜tutorial_fishing_first_attempt_success_rate

SHA-256：3172590d2ec8a72f7284e537916f8e240a2ba7223ea7a41606e68ec65297ee0d。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"首次合法教学尝试有多少角色成功？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中该首次教学尝试outcome=success且is_success=true的角色。","分母/有效样本":"Q(W)完整、合法开始T03且首次合法教学fishing_attempt发生在W的角色。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"100名首次尝试者99成功→0.99。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"fishing_attempt_facts.event_id,attempted_at,activity_context,task_id,attempt_index_context,outcome,is_success；T03开始证据。正式依据：[08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)；[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"同角色多次尝试只选教学上下文第一条；自由首次尝试不能替代。","验收":"L4M40按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"tutorial_fishing_first_attempt_success_rate","metric_name":"首次教学尝试成功率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 41｜tutorial_fishing_catch_rate

SHA-256：f24a582b3a31e21dd7f7fdd16b4d3faefb082ed89ee0b8bfa39690f07bce4d1c。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"进入教学钓鱼的人有多少最终钓获？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中W内至少一次合法教学fishing_attempt成功的角色。","分母/有效样本":"Q(W)完整且在W内合法TaskStart(T03)的角色（含尚未尝试者）。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名合法开始T03中6名教学钓获→0.6。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.started_at,start_event_id；fishing_attempt_facts.attempted_at,activity_context,task_id,is_success,event_id。正式依据：[08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)；[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"教学钓获之后未回接仍计钓获，不计TaskComplete；自由钓获不充当教学钓获。","验收":"L4M41按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"tutorial_fishing_catch_rate","metric_name":"教学钓获角色率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 42｜tutorial_fishing_attempt_success_rate

SHA-256：c94b9031899ca15a6952631a167d98ed91195447028175b5bac0bd204471c750。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"合法教学尝试中多少次成功？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中outcome=success且is_success=true的尝试。","分母/有效样本":"Q(W)合格角色在W内实际发生的合法教学T03钓鱼尝试，成功失败均计。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按fishing_attempt的`event_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=fishing_attempt，entity_key含event_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"5次尝试3成功→0.6，角色数不参与分母。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"fishing_attempt_facts.event_id,role_id,attempted_at,activity_context,task_id,outcome,is_success。正式依据：[08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；fishing_attempt；成员唯一键 `event_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"一人多次尝试分别计数；重复投递同event_id仅一次。","验收":"L4M42按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"tutorial_fishing_attempt_success_rate","metric_name":"教学钓鱼尝试成功率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 43｜tutorial_return_after_catch_rate

SHA-256：bdb33100f771ed913bd389e1360f7b3bd63fc14b40730f9982d5b5f23cebd6ee。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"已钓获角色有多少完成回接节点？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中在W内随后合法TaskProgress(T03,fishing_step:1→2)完成回接的角色。","分母/有效样本":"Q(W)完整且W内已有合法首次教学成功钓获的角色。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名教学钓获者8名回接→0.8。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"fishing_attempt_facts.event_id,is_success,attempted_at；events.details.task_id,progress_key,value_before,value_after,ts,event_seq。正式依据：[07-02](../../01_现行正式规范/01_公共规则/07-02_十类事件Schema与行为状态约束_V1.4.md)；[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"钓获/回接/交付分别取真实进度事件；只有钓获不计回接。","验收":"L4M43按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"tutorial_return_after_catch_rate","metric_name":"钓获后教学回接完成率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 44｜free_fishing_participation_rate

SHA-256：70de3bfaa46392feae5b076f6b6a88d44d5cd3968a28d350ca5dc8eab665abfe。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"解锁自由钓鱼的人有多少实际参与？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中解锁后在W内至少一次合法activity_context=free、task_id=null的fishing_attempt角色。","分母/有效样本":"Q(W)完整且W内首次教学钓获成功、由此已解锁free_fishing的角色。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名解锁者4名自由钓鱼→0.4。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"fishing_attempt_facts.attempted_at,activity_context,task_id,event_id,is_success；教学成功事件与自由事件的ts/event_seq。正式依据：[07-04-03](../../01_现行正式规范/02_五阶段业务规则/07-04-03_T03钓鱼行为规则_V1.1.md)；[07-05](../../01_现行正式规范/03_指标依赖/07-05_指标来源与漏斗资格一致性口径_V1.0.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"解锁本身不代表实际参与；W外自由尝试不计。","验收":"L4M44按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"free_fishing_participation_rate","metric_name":"自由钓鱼参与率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 45｜party_signup_rate

SHA-256：f63ef2fa4656b1522bcf67e32ed1370f849abfe29b2634f66ce6378e7cccd9b5。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"具备 T04 报名资格的角色中有多少实际成功报名？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中signup_at在W的合法成功party_signup角色。","分母/有效样本":"Q(W)完整、W内合法开始T04且窗口内存在至少一次符合T04条件的可执行报名机会的角色。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"报名机会用当前批次排期、真实会话/预算与任务状态按T04重放验证；报名动作须实际完成。目标场次可在W外，本指标只统计报名时刻；入场指标另用场次时间。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名有资格角色中7名成功报名→0.7。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.started_at,start_event_id；party_registration_facts.signup_at,registration_event_id；party_slots.scheduled_start_at；会话与T04资格配置。正式依据：[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)；[08-02B-2](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"无合法未来场次者不进可报名分母；不能以无报名反推无资格。","验收":"L4M45按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"party_signup_rate","metric_name":"T04 合法报名率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 46｜party_entry_rate

SHA-256：faf74a31d5e487c1d006f1f7a50ab49dd14d417b45a54e77f1bb5cc5e815cbf0。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"已得到判定结果的报名中有多少实际合法入场？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中entered_flag=true且entry_event_id关联合法PartyMatchStart的报名。","分母/有效样本":"Q(W)角色的合法报名，signup_at及scheduled_start_at均在W；已获得合法入场或F01明确missed判定的报名次数。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按party_registration的`registration_event_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"F01/F02完整适用；开场时刻是本指标时间锚点；待判定registered和待关联/冲突报名不进已判定分母，迟到日志按新快照重算。","成员引用":"numerator/denominator JSONL；entity_grain=party_registration，entity_key含registration_event_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"80次已判定报名60次入场→0.75。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"party_registration_facts.registration_event_id,signup_at,scheduled_start_at,entered_flag,missed_flag,registration_status,entry_event_id；party_slots/party_instance_registry。正式依据：[08-02B-2 §F01/F02](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)；[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；party_registration；成员唯一键 `registration_event_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未开场或关键入场证据冲突不能直接算missed；场次在W外不进本指标。","验收":"L4M46按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"party_entry_rate","metric_name":"派对报名入场率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 47｜party_missed_rate

SHA-256：e3f69339feff6d600b93c0292788ecf660ddd981f073c5514ea14667f3dced5f。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"已得到判定结果的报名中有多少被当前快照判定错过？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中registration_status=missed、missed_flag=true、entered_flag=false的报名。","分母/有效样本":"Q(W)角色的合法报名，signup_at及scheduled_start_at均在W；已获得合法入场或F01明确missed判定的报名次数。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按party_registration的`registration_event_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"F01/F02完整适用；开场时刻是本指标时间锚点；待判定registered和待关联/冲突报名不进已判定分母，迟到日志按新快照重算。","成员引用":"numerator/denominator JSONL；entity_grain=party_registration，entity_key含registration_event_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"80次已判定报名20次missed→0.25。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"party_registration_facts.registration_event_id,signup_at,scheduled_start_at,entered_flag,missed_flag,registration_status,entry_event_id；party_slots/party_instance_registry。正式依据：[08-02B-2 §F01/F02](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)；[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；party_registration；成员唯一键 `registration_event_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未开场或关键入场证据冲突不能直接算missed；场次在W外不进本指标。","验收":"L4M47按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"party_missed_rate","metric_name":"派对报名错过率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 48｜party_normal_completion_rate

SHA-256：4fa37b297ffc4bee25325df2056a519b456d3d5106a2d3d6ad69850759e439e3。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"具有合法完整结束证据的参与中有多少正常结算？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中end_reason=completed、normal_completion_flag=true、early_leave_flag=false的参与。","分母/有效样本":"Q(W)角色的合法教学参与，started_at、ended_at均在W；end_event_id非null，end_reason∈{completed,left}且结束证据完整。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按party_session的`role_id,party_instance_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"实际结算/离场时间ended_at为结束锚点；验证end_event_id对应PartyMatchEnd的details.end_reason及两个事实标记一致；缺结束者排除，不当失败。","成员引用":"numerator/denominator JSONL；entity_grain=party_session，entity_key含role_id,party_instance_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"50次完整结束参与40次正常结算→0.8。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"party_session_facts.started_at,ended_at,end_event_id,end_reason,normal_completion_flag,early_leave_flag,registration_event_id；events.details.end_reason。正式依据：[08-02B-2 §4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)；[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；party_session；成员唯一键 `role_id,party_instance_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"end_event_id缺失不能只凭flag计入；同一参与重复记录须去重或报冲突。","验收":"L4M48按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"party_normal_completion_rate","metric_name":"派对正常结算率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 49｜party_early_leave_rate

SHA-256：08ee2d458fc06fe9d27adced7b0c8af9a178382b0a309a753874561ff4861150。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"具有合法完整结束证据的参与中有多少提前离场？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中end_reason=left、early_leave_flag=true、normal_completion_flag=false的参与。","分母/有效样本":"Q(W)角色的合法教学参与，started_at、ended_at均在W；end_event_id非null，end_reason∈{completed,left}且结束证据完整。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按party_session的`role_id,party_instance_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"实际结算/离场时间ended_at为结束锚点；验证end_event_id对应PartyMatchEnd的details.end_reason及两个事实标记一致；缺结束者排除，不当失败。","成员引用":"numerator/denominator JSONL；entity_grain=party_session，entity_key含role_id,party_instance_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"50次完整结束参与10次提前离场→0.2。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"party_session_facts.started_at,ended_at,end_event_id,end_reason,normal_completion_flag,early_leave_flag,registration_event_id；events.details.end_reason。正式依据：[08-02B-2 §4](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-2_钓鱼与派对业务事实表字段字典_V1.3.md)；[07-04-04](../../01_现行正式规范/02_五阶段业务规则/07-04-04_T04派对场次与教学规则_V1.2.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；party_session；成员唯一键 `role_id,party_instance_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"end_event_id缺失不能只凭flag计入；同一参与重复记录须去重或报冲突。","验收":"L4M49按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"party_early_leave_rate","metric_name":"派对提前离场率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 50｜tutorial_crop_plant_rate

SHA-256：5344250f56d89b1cbbc75897b1f0bc7a94dc065a4c40dfba62b225d1bd2f01b1。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"已合法开始 T05 的角色中有多少实际播种？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中W内有合法教学小麦PlantResult的角色。","分母/有效样本":"Q(W)完整且W内合法开始T05的角色。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按role的`role_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=role，entity_key含role_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10名T05已开始角色6名播种→0.6。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"task_facts.started_at,start_event_id；crop_cycle_facts.planted_at,plant_event_id,activity_context,task_id,crop_id。正式依据：[08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；role；成员唯一键 `role_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"仅解锁/选择农场而无实际播种不进分子。","验收":"L4M50按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"tutorial_crop_plant_rate","metric_name":"T05 教学小麦播种率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 51｜tutorial_crop_boost_rate

SHA-256：58ecfb55e58ddde45ee8d5519ea5595f63ba9a26309d754127d1af1df446a280。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"具备完整加速机会观察的教学轮次中有多少实际成功加速？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中boost_used=true且boost_event_id合法、boost_used_at位于W内并满足boost_used_at<natural_mature_at、实际操作起点>=boost_available_at的轮次。成功加速本身形成effective_mature_at，不以此相同终点排除成功事件。","分母/有效样本":"Q(W)完整角色在W播种的合法教学小麦轮次；boost_available_at在W且早于natural_mature_at，开放时仍growing并具有T05药水资格。机会观察区间截至min(natural_mature_at,W结束)，由Q(W)及当前接收完整性覆盖；不要求玩家已经选择使用。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按crop_cycle的`role_id,crop_cycle_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"到达开放只表示机会；按T05/D02/D03校验实际用药，已离线不伪造用药；当前所有必要资格和数据完整性已验证。","成员引用":"numerator/denominator JSONL；entity_grain=crop_cycle，entity_key含role_id,crop_cycle_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"40轮合格机会中10轮合法加速→0.25。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"crop_cycle_facts.planted_at,boost_available_at,boost_used,boost_used_at,boost_event_id,effective_mature_at；T05配置及会话证据。正式依据：[08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)；[07-04-05](../../01_现行正式规范/02_五阶段业务规则/07-04-05_T05农场种植与教学规则_V1.2.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；crop_cycle；成员唯一键 `role_id,crop_cycle_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未到开放或观察不足排除；boost_used=false不解释为拒绝次数。","验收":"L4M51按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"tutorial_crop_boost_rate","metric_name":"教学轮次加速使用率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 52｜tutorial_crop_natural_maturity_rate

SHA-256：c92a6de2f0f5829273f8becc187a7fe500bb7bc181a72c72c85fb376b15260dd。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"已实际成熟且方式明确的教学轮次中有多少自然成熟？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中maturity_mode=natural的轮次。","分母/有效样本":"Q(W)完整角色在W合法播种且实际成熟时刻在W的教学小麦轮次，maturity_mode∈{natural,boosted}。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按crop_cycle的`role_id,crop_cycle_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"numerator/denominator JSONL；entity_grain=crop_cycle，entity_key含role_id,crop_cycle_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"80轮确定成熟方式中60轮自然→0.75。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"crop_cycle_facts.planted_at,effective_mature_at,maturity_mode,crop_status_asof,plant_event_id,boost_event_id。正式依据：[08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；crop_cycle；成员唯一键 `role_id,crop_cycle_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"预计成熟在W但实际尚未成熟不计；growing的mode=null不能预记natural。","验收":"L4M52按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"tutorial_crop_natural_maturity_rate","metric_name":"教学轮次自然成熟率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```

#### 定义 53｜tutorial_crop_return_within_24h_rate

SHA-256：ed5457e64062f5eac0cdbd8efccf44360afba6a809340e745ef6783d99652515。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完整观察成熟后 24 小时的教学轮次中有多少在收割前发生新登录？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中W24内、实际合法收割之前有合法新LoginRole的轮次；first_login_after_maturity_at经F03顺序校验。","分母/有效样本":"满足组合资格、已经实际成熟的教学小麦轮次，且matured_while_offline_flag=true（成熟时可确认离线）。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按crop_cycle的`role_id,crop_cycle_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"O>=W24终点，P>=W24终点，抽取完整且相关证据无关键冲突；成熟时刻本身须<O。离线标记false排除为不适用，null排除为证据不足；自然成熟同秒新登录可0秒。","成员引用":"numerator/denominator JSONL；entity_grain=crop_cycle，entity_key含role_id,crop_cycle_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"50轮离线成熟且24h完整观察中20轮收割前新登录→0.4。","正式 window_id":"`maturity_24h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"crop_cycle_facts.role_id,crop_cycle_id,planted_at,effective_mature_at,matured_while_offline_flag,first_login_after_maturity_at,harvested_at,harvest_event_id；LoginRole/HarvestResult/会话证据。正式依据：[08-02B-3 §F03](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)；本轮F2/F3/C02-W01。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；crop_cycle；成员唯一键 `role_id,crop_cycle_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"组合资格：角色Q(task_168h)完整，合法教学小麦planted_at及effective_mature_at在task_168h内；行为W24=[effective_mature_at,effective_mature_at+24h)，Q(W24)完整。24h终点可超出168h终点，行为按W24统计。","边界案例":"成熟时在线即使随后登录，不进回访率分母；成熟时离线且同秒新登录，满足F03可计回访。","验收":"L4M53按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"tutorial_crop_return_within_24h_rate","metric_name":"教学作物成熟后 24 小时回访率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"maturity_24h"}
```

#### 定义 54｜tutorial_crop_harvest_within_24h_rate

SHA-256：f36175bdf4b2a540ef8572de8378e762c5f9692d2750b8f3a10984a37522879c。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完整观察成熟后 24 小时的教学轮次中有多少实际收割？","具体公式":"`N/D；D=0时null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"分母中harvest_event_id合法且harvested_at在W24的轮次。","分母/有效样本":"满足组合资格、已经实际成熟的教学小麦轮次。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按crop_cycle的`role_id,crop_cycle_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"O>=W24终点，P>=W24终点，抽取完整且相关证据无关键冲突；成熟时刻本身须<O。不附加成熟时离线条件；收割操作起点须>=effective_mature_at。","成员引用":"numerator/denominator JSONL；entity_grain=crop_cycle，entity_key含role_id,crop_cycle_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"50轮24h完整观察中15轮合法收割→0.3。","正式 window_id":"`maturity_24h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"crop_cycle_facts.role_id,crop_cycle_id,planted_at,effective_mature_at,matured_while_offline_flag,first_login_after_maturity_at,harvested_at,harvest_event_id；LoginRole/HarvestResult/会话证据。正式依据：[08-02B-3 §F03](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)；本轮F2/F3/C02-W01。","空集合、null及不完整观察":"D=0时metric_value=null/zero_denominator，分子分母成员文件仍存在；观察不足不是失败。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"ratio；ratio；crop_cycle；成员唯一键 `role_id,crop_cycle_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"组合资格：角色Q(task_168h)完整，合法教学小麦planted_at及effective_mature_at在task_168h内；行为W24=[effective_mature_at,effective_mature_at+24h)，Q(W24)完整。24h终点可超出168h终点，行为按W24统计。","边界案例":"O恰好等于24h终点可完整覆盖；O等于成熟时刻不能计成熟。","验收":"L4M54按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"tutorial_crop_harvest_within_24h_rate","metric_name":"教学作物成熟后 24 小时收割率","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"maturity_24h"}
```

#### 定义 55｜tutorial_crop_mature_to_harvest_p50

SHA-256：e9e4e31af38b728321f8980a4c37ef239dc4cbccde0443d21b8d0359b712759e。

```json
{"canonicalization_version":"CJ02-1","clauses":{"下钻路径":"metric_results→相同筛选/窗口的成员文件→对应L3/role_features→原始events→场景配置和规格；不得跨窗口借用当前布尔特征。","业务问题":"完整合法收割的教学轮次成熟后多久收割？","具体公式":"`Type7(mature_to_harvest_seconds,p=0.5)；n=0为null`；N/D分别为上述同一集合内去重实体数。非比例不套分子分母。","分子/统计量":"不适用；sample_value=mature_to_harvest_seconds。","分母/有效样本":"不适用比例分母；样本为Q(W)角色在W合法播种、成熟并实际收割的教学小麦轮次，时间证据完整。","去重规则":"先校验原始(batch_id,event_id)去重及事实主键，再按crop_cycle的`role_id,crop_cycle_id`排序去重；同键冲突阻止发布。","完整观察与业务资格":"Q(W)、合法事件、同批同快照及相同筛选/分组。","成员引用":"sample JSONL；entity_grain=crop_cycle，entity_key含role_id,crop_cycle_id；路径、排序、哈希及行数执行7.35—7.37；行为成员关联实际事实主键与event_id。","正常案例":"10、20、30秒→P50=20。","正式 window_id":"`task_168h`〔C02-W01，已审核规则保留〕。","真实字段与来源":"crop_cycle_facts.planted_at,effective_mature_at,harvested_at,harvest_event_id,mature_to_harvest_seconds。正式依据：[08-02B-3](../../02_第八轮_数据字典与分析指标/01_分阶段已确认/08-02B-3_农场作物轮次事实表字段字典_V1.3.md)。","空集合、null及不完整观察":"无有效样本时metric_value=null/no_valid_sample；必要计时缺失按原因排除，不使用部分值。","筛选与分组":"第7.33节登记的字段与操作；分子、分母、样本和所有下钻回查使用相同filter_signature/group_by_signature/group_key_json。snapshot_asof行为分组须显式注明。","类型、单位、实体":"quantile；seconds；crop_cycle；成员唯一键 `role_id,crop_cycle_id`（外加batch_id、snapshot_id）。","起止、锚点与组合资格":"W=[first_login_at,first_login_at+168h)；Q(W)成立；所有指定事件锚点落在W，窗口外证据可作身份校验但不补成窗口内成功。","边界案例":"未收割的mature_unharvested_seconds_asof不能代替完整耗时。","验收":"L4M55按本条正常/边界执行设计；L4V2系列补充空集合、观察不足、迟到、重复及坏引用；尚未运行。"},"metric_id":"tutorial_crop_mature_to_harvest_p50","metric_name":"教学作物成熟至收割耗时中位数","metric_version":"V1.0","shared_contract_sha256":"a13bd89bcac7e77c9a9655e47f226c6f0f84bdb508d6ac45cda0bf015b054031","window_id":"task_168h"}
```
