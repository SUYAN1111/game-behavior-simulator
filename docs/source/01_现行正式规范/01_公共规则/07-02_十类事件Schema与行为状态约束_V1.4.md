# 07-02｜十类事件 Schema 与行为状态约束 V1.4

## 文档信息

- 项目：网易《星绘友晴天》新手行为分析
- 阶段：第七轮第二部分及第三部分一致性修订、第四部分 T04 事件登记
- 版本：V1.4
- 状态：已确认
- 前置规格：`07-01_公共日志字段与全局关联规则_V1.2.md`
- 关联规格：`07-03_角色画像与动态行为生成规则_V1.2.md`、`07-04-04_T04派对场次与教学规则_V1.2.md`
- 版本关系：V1.4 为完整现行版本；V1.0—V1.3 保留作为历史版本

### 版本修订记录

| 版本 | 主要内容 |
|---|---|
| V1.0 | 十类行为事件、核心 Details Schema、任务状态、农场与派对行为、有效操作时间和验收规则 |
| V1.1 | 补充 `explore_activity`、`wait_segment` 和 `wait_seconds`；明确 D01—D05 决策与事件的映射；完善实际等待、有效操作、派对参与和会话时间的计算关系 |
| V1.2 | 增加 `ActionPerformed(party_signup)` 动作登记、Details Schema、报名与入场关联、错过场次派生状态，以及 E35—E44 测试；顶层事件仍为十类 |
| V1.3 | 锁定 T03 钓鱼尝试事件、T01—T05 动作映射、四类有效操作计时来源与派对缺席补算资格 |
| V1.4 | 区分 T04 行为决策与场次调度，明确 T05 的 D02→D03→成功使用事件链和自主探索注册映射 |

本文件定义游戏模拟中十类行为事件的结构与语义，并通过场景规则完成状态转换和事件验证。

所有原始事件共用已经锁定的十个公共字段：

`ts`、`account`、`role_id`、`role_name`、`event_name`、`event_id`、`session_id`、`event_seq`、`ingested_at`、`details`。

本文件重点规定 `details`、事件触发条件、状态关系、操作时间与验证规则。

---

# 一、事件体系

## 1.1 事件分类

| 类别 | 事件 | 业务含义 |
|---|---|---|
| 会话 | `LoginRole` | 角色实际登录 |
| 会话 | `SessionEnd` | 角色实际结束会话 |
| 任务 | `TaskStart` | 任务进入进行中 |
| 任务 | `TaskProgress` | 关键任务进度变化 |
| 任务 | `TaskComplete` | 任务满足完成条件 |
| 操作 | `ActionPerformed` | 独立操作及执行结果 |
| 农场 | `PlantResult` | 成功播种 |
| 农场 | `HarvestResult` | 实际收割成功 |
| 派对 | `PartyMatchStart` | 实际进入派对 |
| 派对 | `PartyMatchEnd` | 派对正常结算或提前离场 |

首版共十类 `event_name`。

业务动作通过通用 `ActionPerformed` 的动作注册表扩展。

## 1.2 事件、状态与结果

事件描述实际行为，状态管理器维护当前业务状态，分析程序根据事件计算结果。

例如：

```text
PlantResult
    ↓
作物成长状态更新
    ↓
ActionPerformed(use_acceleration)
    ↓
作物可收割状态更新
    ↓
HarvestResult
    ↓
任务完成条件检查
    ↓
TaskComplete(T05)
```

其中收割事件代表玩法行为，任务完成事件代表主线完成结果。

同一秒可以生成多个事件，通过 `event_seq` 保持实际逻辑顺序。

## 1.3 验证架构

| 层级 | 验证内容 |
|---|---|
| 公共字段 | 字段完整性、基础类型、时间格式及标识 |
| 事件 Schema | `details` 字段、类型、枚举、条件字段 |
| 业务状态 | 任务条件、玩法状态及合法转换 |
| 事件流 | 会话关系、顺序、跨事件关联与一致性 |

通用事件处理器依次验证当前动作、计算候选状态及事件、验证结果，并原子提交。

---

# 二、十类事件的 Schema 与规则

## 2.1 `LoginRole`

**触发条件：** 角色成功进入游戏并开始新的登录会话。

**Details：**

```json
{}
```

**状态变化：**

```text
online: false → true
```

**业务规则：**

- 每次实际登录生成一条 `LoginRole`。
- 新登录创建新的 `session_id`。
- 同一会话内各事件使用相同会话编号。
- 任务进度、设施建设、地心等级、已播种作物与未完成操作进度跨会话保留。
- 登录时依据场景规则和模拟时钟更新可推导的状态，例如离线期间的作物成熟状态。

**校验：** 登录时角色处于离线状态；同角色会话按实际时间顺序依次发生。

## 2.2 `SessionEnd`

**触发条件：** 玩家实际结束当前登录会话。

**Details：**

```json
{}
```

**状态变化：**

```text
online: true → false
```

**业务规则：**

- 结束当前 `session_id`。
- 保存任务及活动的持久状态。
- 玩家主动退出正在参与的派对时，先记录 `PartyMatchEnd(left)`，再记录 `SessionEnd`。
- 观察截止时未发生真实退出的会话，保持“结束未观测”状态。

**校验：** 对应会话存在且处于在线状态，每次会话对应至多一次真实结束事件。

## 2.3 `TaskStart`

**触发条件：** 已解锁的主线任务实际进入进行中状态。

| 字段 | JSON 类型 | 必填 |
|---|---|---|
| `task_id` | string | 是 |

**Details 示例：**

```json
{
  "task_id": "T02"
}
```

**首版主线顺序：**

```text
T01 → T02 → T03 → T04 → T05
```

**业务规则：**

- 任务解锁和任务实际开始分别管理。
- T02—T05 的开始依赖上一阶段完成。
- 同角色同主线任务只产生一次有效 `TaskStart`。
- 跨会话继续任务沿用原任务开始时间与当前进度。

## 2.4 `TaskProgress`

**触发条件：** 当前进行中的任务发生合法关键进度变化。

| 字段 | JSON 类型 | 必填 | 说明 |
|---|---|---|---|
| `task_id` | string | 是 | 所属任务 |
| `progress_key` | string | 是 | 进度属性 |
| `value_before` | integer | 是 | 变化前值 |
| `value_after` | integer | 是 | 变化后值 |
| `active_seconds` | integer | 条件字段 | 本次进度操作贡献的有效时间 |

`active_seconds` 的单位为秒，取非负整数。缺少该字段表示当前事件未提供有效操作时间证据。

**任务进度配置：**

| 任务 | 进度键 | 初始值 | 完成值 | 转换规则 |
|---|---|---:|---:|---|
| T01 | `facility_count` | 0 | 6 | 每次成功建设一项设施后 +1 |
| T02 | `core_level` | 1 | 8 | 逐级 +1 |
| T03 | `fishing_step` | 0 | 3 | 按关键步骤依次 +1 |

**T03 步骤：**

| 值 | 含义 |
|---:|---|
| 0 | 尚未完成关键步骤 |
| 1 | 成功钓获 |
| 2 | 完成回接 |
| 3 | 完成交付 |

这些编号属于项目模拟任务配置。

**示例：**

```json
{
  "task_id": "T02",
  "progress_key": "core_level",
  "value_before": 4,
  "value_after": 5,
  "active_seconds": 110
}
```

**业务规则：**

1. 当前任务处于进行中。
2. `progress_key` 属于该任务的进度定义。
3. `value_before` 与当前状态一致。
4. `value_after` 满足该进度的转换规则。
5. 更新状态并生成事件。
6. 达到任务完成条件时，随后生成 `TaskComplete`。

对于跨会话完成的一个进度节点，已投入而尚未形成节点的操作时间由 `ActionPerformed(task_work_segment)` 记录。

## 2.5 `TaskComplete`

**触发条件：** 当前主线任务满足场景定义的完成条件。

| 字段 | JSON 类型 | 必填 |
|---|---|---|
| `task_id` | string | 是 |

**示例：**

```json
{
  "task_id": "T02"
}
```

**任务条件：**

| 任务 | 完成条件 |
|---|---|
| T01 | 设施建设达到 6 |
| T02 | 地心等级达到 8 |
| T03 | 钓鱼教学完成最终交付步骤 |
| T04 | 对应教学派对正常结算 |
| T05 | 对应教学种植轮次满足场景教学完成条件 |

T05 具体的加速、自然成熟及收割完成规则，归入农场场景配置。

**业务规则：**

- 完成事件对应已经开始的任务。
- 同一主线任务最多有一条有效完成记录。
- 同一秒完成关键行为与任务时，先写入行为事件，再写入完成事件。

## 2.6 `ActionPerformed`

**触发条件：** 玩家完成一次具有分析价值、需要独立记录的操作或等待片段。

### 基础字段

| 字段 | JSON 类型 | 必填 | 含义 |
|---|---|---|---|
| `action_id` | string | 是 | 操作类型 |
| `target_type` | string | 是 | 目标对象类别 |
| `target_id` | string | 是 | 目标对象标识 |
| `outcome` | string | 是 | 本次执行结果 |
| `task_id` | string 或 null | 是 | 对应任务，自主活动为 null |
| `active_seconds` | integer | 条件字段 | 本次有效操作时间 |
| `wait_seconds` | integer | 条件字段 | 本次实际等待时间 |

### 操作结果

| `outcome` | 含义 |
|---|---|
| `success` | 操作成功执行，完成当前动作目标 |
| `failed` | 操作符合执行条件，但未达到预期业务结果 |

### 动作注册表（V1.2）

| `action_id` | 业务含义 | `target_type` | 时间字段 | 启用方式 |
|---|---|---|---|---|
| `use_acceleration` | 使用农场加速 | `crop_cycle` | `active_seconds` | 核心 |
| `task_work_segment` | 尚未形成下一进度节点的任务操作 | `task` | `active_seconds` | 核心 |
| `explore_activity` | 参与已解锁的自主探索活动 | `optional_activity` | `active_seconds` | 核心 |
| `wait_segment` | 实际等待一个业务机会 | `party_slot` 或 `crop_cycle` | `wait_seconds` | 核心 |
| `fishing_attempt` | 一次可观察的钓鱼尝试 | `fishing_task` 或 `fishing_spot` | `active_seconds` | T03 正式运行必需 |
| `party_signup` | 成功报名未来合法派对场次 | `party_slot` | `active_seconds` | T04 派对教学 |

### A. `use_acceleration`

```json
{
  "action_id": "use_acceleration",
  "target_type": "crop_cycle",
  "target_id": "C-B1",
  "outcome": "success",
  "task_id": "T05",
  "active_seconds": 5
}
```

作用于合法存在、当前允许加速的作物轮次。

成功后更新对应的成长状态，并为后续收割分析提供加速证据。

### B. `task_work_segment`

```json
{
  "action_id": "task_work_segment",
  "target_type": "task",
  "target_id": "T02",
  "outcome": "success",
  "task_id": "T02",
  "active_seconds": 180
}
```

用于记录一段已完成、但尚未使任务达到下一关键进度节点的有效操作。

操作贡献保留在对应任务的内部进度状态中。

例如第一天投入 180 秒、第二天投入 120 秒完成升级，两段操作累计为 300 秒。

### C. `explore_activity`

```json
{
  "action_id": "explore_activity",
  "target_type": "optional_activity",
  "target_id": "optional_exploration_01",
  "outcome": "success",
  "task_id": null,
  "active_seconds": 180
}
```

用于记录玩家在主线之外实际完成的探索操作。

`target_id` 对应场景活动注册表中的具体已解锁活动。

活动编号示例不代表已经确定的游戏正式活动名称。

### D. `wait_segment`

```json
{
  "action_id": "wait_segment",
  "target_type": "party_slot",
  "target_id": "P-20261102-2000",
  "outcome": "success",
  "task_id": "T04",
  "wait_seconds": 600
}
```

也可用于农场：

```json
{
  "action_id": "wait_segment",
  "target_type": "crop_cycle",
  "target_id": "C-B1",
  "outcome": "success",
  "task_id": "T05",
  "wait_seconds": 300
}
```

**业务语义：**

- `wait_segment` 记录玩家实际选择并完成的一段在线等待。
- `wait_seconds` 为正整数，单位秒。
- `outcome=success` 表示等待片段实际发生，不表示等待目标已经实现。
- 对派对等待决策，每次模拟推进最多 600 秒。
- 等待片段可以在场次开放、会话时间上限或状态变化时提前结束。
- 事件 `ts` 表示本次等待片段结束时刻。
- 一次等待时间区间根据 `ts` 与 `wait_seconds` 复原。
- `wait_seconds` 单独累计，不计入 `active_seconds`。

例如派对还需等待 10 分钟，但玩家当前会话只剩 3 分钟，可记录一个实际完成的 180 秒等待片段。

### E. `fishing_attempt`

T03 正式运行中的每次教学或自主钓鱼尝试必须记录 `ActionPerformed(fishing_attempt)`，包括成功和失败；不能仅凭 `TaskProgress` 推断尝试次数。

成功钓获所带来的教学进度变化由 `TaskProgress(fishing_step)` 记录。

教学尝试使用 `target_type=fishing_task`、`target_id=T03`、`task_id=T03`；首次成功后开放的自主钓鱼使用 `target_type=fishing_spot`、场景注册的 `target_id`、`task_id=null`。两者均带 `active_seconds`，成功率与时长按 T03 场景规则计算；自主钓鱼不生成 T03 进度事件。

### F. `party_signup`

`party_signup` 使用已有的 `ActionPerformed` 基础字段。本版本的 T04 教学报名使用以下固定结构。

| 字段 | 类型 | 约束 |
|---|---|---|
| `action_id` | string | 固定 `party_signup` |
| `target_type` | string | 固定 `party_slot` |
| `target_id` | string | 合法 `party_slot_id` |
| `outcome` | string | 成功报名记录使用 `success` |
| `task_id` | string | 固定 `T04` |
| `active_seconds` | integer | V1.0 场景配置为 5 秒 |

```json
{
  "action_id": "party_signup",
  "target_type": "party_slot",
  "target_id": "PS-20261102-1920",
  "outcome": "success",
  "task_id": "T04",
  "active_seconds": 5
}
```

该 JSON 为 `ActionPerformed.details` 的完整示例。

一次成功报名表示：

1. 玩家已经开始 T04。
2. 目标派对场次存在并且尚未开场。
3. 玩家满足当前场次的报名条件。
4. 报名操作已经实际完成。
5. 角色与目标场次建立有效报名关系。

成功报名之后，玩家可以继续进行其他已解锁活动、主动等待或退出游戏。

`ActionPerformed(party_signup).ts` 为报名操作完成时刻。报名操作的有效时间区间为：

```text
[ts - active_seconds, ts)
```

该区间属于玩家当前有效会话。

`target_id` 对应 `party_slots.party_slot_id`。成功报名必须指向当前批次中存在的合法场次。

```text
ActionPerformed(party_signup).details.target_id
    ↓
party_slots.party_slot_id
```

实际入场事件继续使用 `PartyMatchStart`：

```text
PartyMatchStart.details.party_instance_id
    ↓
party_instance_registry.party_instance_id
    ↓
party_instance_registry.party_slot_id
    ↓
party_slots.party_slot_id
```

对于 T04 教学参与，合法入场应能找到该角色对应场次的有效成功报名。

入场后由 `PartyMatchEnd(left | completed)` 记录提前离场或正常结算。正常结算后可以触发 `TaskComplete(T04)`；报名成功本身不直接触发任务完成。

已成功报名，但场次开场时未实际入场的情况，由报名记录、日程表与实际入场日志共同判断。在完整的事件观察条件下，使用 `registration_status = missed` 作为业务状态和派生事实值，不增加新的顶层 `event_name`。后续迟到日志补算时，更新相应参与事实。

完整观察资格依赖批次的观察截止覆盖场次开场及入场判定点、处理截止覆盖该快照接收范围。缺少有效报名、场次映射或足够的截止信息时，保留未知/待观察，不判为 `missed`；后续合法迟到入场事件按原事件时间补算。

### 条件字段关系

`active_seconds` 与 `wait_seconds` 分别表示有效操作和实际等待。

`wait_segment` 使用 `wait_seconds`，其他已登记的操作按各自规则使用 `active_seconds`。

对于模拟器已明确生成的有效操作时长，输出相应时间证据；外部日志缺少时间证据时，在事实表保留缺失状态。

## 2.7 `PlantResult`

**触发条件：** 玩家实际成功播种一轮作物。

| 字段 | JSON 类型 | 必填 |
|---|---|---|
| `crop_cycle_id` | string | 是 |
| `crop_id` | string | 是 |
| `activity_context` | string | 是 |
| `task_id` | string 或 null | 是 |
| `active_seconds` | integer | 条件字段 |

`activity_context` 取值：

- `task`：主线任务。
- `free`：自主活动。
- `unknown`：活动来源未知。

**示例：**

```json
{
  "crop_cycle_id": "C-B1",
  "crop_id": "wheat",
  "activity_context": "task",
  "task_id": "T05",
  "active_seconds": 20
}
```

**状态处理：**

- 创建种植轮次。
- 记录作物、播种时间、来源和任务关联。
- 根据场景成长规则推进成熟状态。
- 保留加速状态和实际收割状态。
- 自然成熟可发生在玩家离线期间。
- 每个种植轮次对应一次成功播种。

## 2.8 `HarvestResult`

**触发条件：** 玩家在线实际收割一轮达到收割条件的作物。

| 字段 | JSON 类型 | 必填 |
|---|---|---|
| `crop_cycle_id` | string | 是 |
| `boost_used` | boolean 或 null | 是 |
| `active_seconds` | integer | 条件字段 |

**示例：**

```json
{
  "crop_cycle_id": "C-B1",
  "boost_used": true,
  "active_seconds": 25
}
```

**`boost_used`：**

- `true`：该轮此前存在成功的加速操作。
- `false`：该轮没有成功使用加速。
- `null`：加速状态证据未知，适用于未来不完整外部日志。

正常模拟生成批次记录明确的布尔值。

**业务规则：**

- 对应播种轮次存在。
- 作物处于可收割状态。
- 玩家实际在线。
- 同一轮作物此前未成功收割。
- 加速标记与该轮 `ActionPerformed(use_acceleration)` 记录一致。
- 收割后检查相应的任务完成条件。

## 2.9 `PartyMatchStart`

**触发条件：** 玩家实际进入符合当前场景规则的派对场次。

| 字段 | JSON 类型 | 必填 |
|---|---|---|
| `party_instance_id` | string | 是 |
| `theme_id` | string 或 null | 是 |
| `activity_context` | string | 是 |
| `task_id` | string 或 null | 是 |

**示例：**

```json
{
  "party_instance_id": "P-20261102-2000",
  "theme_id": "joy",
  "activity_context": "task",
  "task_id": "T04"
}
```

**业务规则：**

- 场次存在并满足开放及入场条件。
- 玩家在线且拥有玩法参与资格。
- 教学参与关联已经开始的 T04，并能找到该角色对应场次的有效成功 `party_signup`。
- 单名玩家同一时刻只能实际参与一场派对。
- 多名不同角色可参加同一共享场次。
- 等待排期与实际入场是两个不同状态。
- `PartyMatchStart` 仅在实际入场时产生。

## 2.10 `PartyMatchEnd`

**触发条件：** 玩家实际结束一场派对参与。

| 字段 | JSON 类型 | 必填 |
|---|---|---|
| `party_instance_id` | string | 是 |
| `end_reason` | string | 是 |

**`end_reason`：**

- `completed`：正常结算。
- `left`：提前离场。

**示例：**

```json
{
  "party_instance_id": "P-20261102-2000",
  "end_reason": "completed"
}
```

**业务规则：**

- 对应同角色此前的有效入场事件。
- 同一次场次参与形成至多一次有效结束记录。
- 正常结算后检查 T04 的任务完成条件。
- 提前离场后保留待完成的 T04，可在后续合法场次继续。
- 观察窗口内未见结束记录时，保留未观测结束状态。
- 派对参与时长由入场与结束时间计算。

---

# 三、事件字段汇总

| 事件 | 必填 Details | 条件字段 |
|---|---|---|
| `LoginRole` | `{}` | 无 |
| `SessionEnd` | `{}` | 无 |
| `TaskStart` | `task_id` | 无 |
| `TaskProgress` | `task_id`, `progress_key`, `value_before`, `value_after` | `active_seconds` |
| `TaskComplete` | `task_id` | 无 |
| `ActionPerformed` | `action_id`, `target_type`, `target_id`, `outcome`, `task_id` | `active_seconds`, `wait_seconds` |
| `PlantResult` | `crop_cycle_id`, `crop_id`, `activity_context`, `task_id` | `active_seconds` |
| `HarvestResult` | `crop_cycle_id`, `boost_used` | `active_seconds` |
| `PartyMatchStart` | `party_instance_id`, `theme_id`, `activity_context`, `task_id` | 无 |
| `PartyMatchEnd` | `party_instance_id`, `end_reason` | 无 |

所有 `details` 使用对象类型。

结构校验采用 JSON Schema，业务状态校验使用场景规则。

例如 `TaskProgress` 的通用结构：

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": [
    "task_id",
    "progress_key",
    "value_before",
    "value_after"
  ],
  "properties": {
    "task_id": {
      "type": "string",
      "minLength": 1
    },
    "progress_key": {
      "type": "string",
      "minLength": 1
    },
    "value_before": {
      "type": "integer"
    },
    "value_after": {
      "type": "integer"
    },
    "active_seconds": {
      "type": "integer",
      "minimum": 0
    }
  }
}
```

任务与进度键的对应关系、合法进度变化和完成条件，由场景规则继续验证。

---

# 四、动态决策与原始事件映射

D01—D05 的完整概率公式在 `07-03` 中定义。本文件负责描述其动作执行结果。

| 决策 | 实际执行结果 | 事件记录 |
|---|---|---|
| D01 登录 | 实际成功登录 | `LoginRole` |
| D02 主线开始 | 任务进入进行中 | `TaskStart` |
| D02 主线推进 | 具体任务行为执行 | `TaskProgress` 或相应玩法事件 |
| D02 主线完成 | 状态满足完成条件 | `TaskComplete` |
| D02 自主探索 | 执行已登记的具体活动 | `free_fishing` 生成 `ActionPerformed(fishing_attempt)`；其他活动按注册表使用对应事件 |
| D02 自主社交 | 实际入场及结束 | `PartyMatchStart`、`PartyMatchEnd` |
| D02 等待 | 实际完成等待片段 | `ActionPerformed(wait_segment)` |
| D02 退出 | 实际结束会话 | `SessionEnd` |
| D03 加速 | D02 选中合法农场主线后，D03 决定使用且操作成功 | `ActionPerformed(use_acceleration)`；暂不使用不产生加速事件 |
| T04 报名未来场次 | 建立成功报名记录 | `ActionPerformed(party_signup)` |
| T04 开场满足入场条件 | 实际进入派对 | `PartyMatchStart` |
| T04 正常结算后满足完成条件 | T04 完成并解锁 T05 | `TaskComplete(T04)` |
| D04 派对等待 | 持续等待一段时间 | `ActionPerformed(wait_segment)` |
| D05 提前离场 | 提前结束派对 | `PartyMatchEnd(left)` |
| 场次正常结束时刻 | 持续参与至结算 | `PartyMatchEnd(completed)`；由时间调度处理 |

这里的 D02 等动作属于决策引擎内部动作类别，不是新增的公共事件类型。

如果一个动作使主线满足完成条件，由状态执行器随后生成相应 `TaskComplete`。

---

## 4.1 D02 动作至 T01—T05 的执行映射

| D02 动作与场景状态 | 场景执行结果 | 原始事件 |
|---|---|---|
| `advance_mainline`，T01 可开始或建设中 | 开始任务、完成设施或保留部分工作量 | `TaskStart(T01)`、`TaskProgress(facility_count)` 或 `ActionPerformed(task_work_segment)`；满足六设施条件后 `TaskComplete(T01)` |
| `advance_mainline`，T02 可开始或升级中 | 开始任务、逐级升级或保留部分工作量 | `TaskStart(T02)`、`TaskProgress(core_level)` 或 `ActionPerformed(task_work_segment)`；达到 Lv.8 后 `TaskComplete(T02)` |
| `advance_mainline`，T03 教学中 | 实际钓鱼尝试、回接或交付 | 每次钓鱼生成 `ActionPerformed(fishing_attempt)`；合法进度生成 `TaskProgress(fishing_step)`；完成后 `TaskComplete(T03)` |
| `advance_mainline`，T04 可开始 | 实际开始任务 | `TaskStart(T04)` |
| `advance_mainline`，T04 已开始、未报名且有合法未来场次 | 完成报名 | `ActionPerformed(party_signup)`；不直接入场或完成 |
| T04 未报名且无合法未来场次 | 报名动作无法执行，不进入 D02 合法集合 | 无报名事件 |
| T04 已报名、尚未开场 | D02 可选择合法等待、自主活动或退出；不再用 `advance_mainline` 入场或结算 | 等待、活动或退出的对应事件 |
| T04 已报名且 D02 选择主动等待 | D04 判断是否继续等待 | 实际等待才生成 `ActionPerformed(wait_segment)` |
| 到达场次开场时刻 | 调度器独立校验入场资格 | 合法实际入场生成 `PartyMatchStart` |
| 派对实际参与期间 | D05 或时间边界处理提前离场；正常结束时刻结算 | `PartyMatchEnd(left)` 或 `PartyMatchEnd(completed)`；正常结算后可 `TaskComplete(T04)` |
| `advance_mainline`，T05 可开始 | 实际开始任务 | `TaskStart(T05)` |
| `advance_mainline`，T05 已开始且未播种 | 实际完成教学小麦播种 | `PlantResult` |
| `advance_mainline`，T05 作物生长中且加速资格成立 | D02 选中后调用 D03；D03 决定使用或暂不使用 | 仅成功使用生成 `ActionPerformed(use_acceleration)`；暂不使用无事件且同一时刻不重复抽样 |
| `advance_mainline`，T05 已成熟待收割 | 实际完成收割 | `HarvestResult`，随后满足条件才生成 `TaskComplete(T05)` |
| `explore_optional`，已解锁 `free_fishing` | 自主钓鱼一次 | `ActionPerformed(fishing_attempt)`，`target_type=fishing_spot`、`task_id=null` |
| `explore_optional`，其他已登记活动 | 实际执行探索 | 按注册表使用对应事件；普通探索活动使用 `ActionPerformed(explore_activity)` |
| `social_optional`，有已登记自主派对活动 | 实际入场及结束 | `PartyMatchStart`、`PartyMatchEnd`；首版未启用时不可作为合法候选 |
| `wait`，有合法业务机会 | 实际完成主动等待 | `ActionPerformed(wait_segment)` |
| `end_session` | 实际结束会话 | `SessionEnd` |

上述内部动作不是新的顶层 `event_name`。一个实际时间片段只由一个计时事件承载；达到进度节点时由进度事件承载最后一段时间。

T04 报名及已报名后的等待、自主活动、退出是玩家行为决策；开场入场检查由调度器独立执行，参与期间由 D05 与时间边界处理离场及结算。T05 播种后 300 秒仅开放加速机会，不自动调用 D03 或生成事件；资格成立且 D02 选中合法农场主线后才调用 D03。

# 五、时间记录与计算关系

## 5.1 四类时间

| 时间概念 | 含义 | 主要来源 |
|---|---|---|
| `elapsed_seconds` | 开始到结束的自然经过时间 | 对应行为起止 `ts` |
| `online_overlap_seconds` | 与在线会话重叠的时间 | `LoginRole`、`SessionEnd` |
| `active_seconds` | 实际有效操作时间 | `TaskProgress`、`ActionPerformed`、`PlantResult`、`HarvestResult` 的唯一有效操作片段 |
| `wait_seconds` | 实际主动等待时间 | `ActionPerformed(wait_segment)` |

派对实际参与时间单独由 `PartyMatchStart` 与 `PartyMatchEnd` 计算。

### 举例

```text
19:00  TaskStart(T04)
19:00  开始等待
19:10  wait_segment(600秒)
19:10  SessionEnd

19:55  LoginRole
19:55  继续等待
20:00  wait_segment(300秒)
20:00  PartyMatchStart
```

结果：

```text
T04 开始到派对入场经过时间 = 3600 秒
实际主动等待时间 = 900 秒
```

两种时间指标使用不同的数据来源。

## 5.2 时间片段

对于事件结束时刻 `ts` 和相应持续时长：

```text
start_at = ts - duration_seconds
end_at   = ts
```

时间区间采用左闭右开方式：

```text
[start_at, end_at)
```

持续操作和实际等待片段均位于对应在线会话内。

同一角色同一时刻的活动片段按照实际时间安排组织。

一段时间只能按照其具体活动语义归入相应计时来源。

## 5.3 有效操作的累计

例如：

```text
第一天：
ActionPerformed(task_work_segment, active_seconds=180)

第二天：
TaskProgress(core_level, 4→5, active_seconds=120)
```

该次地心升级的有效操作时间：

```text
180 + 120 = 300 秒
```

任务自然经过时间仍由最初任务开始及最终完成时间计算。

阶段有效操作时间还纳入 `PlantResult.active_seconds`（实际播种）和 `HarvestResult.active_seconds`（实际收割）。四类来源为 `TaskProgress.active_seconds`、`ActionPerformed.active_seconds`、`PlantResult.active_seconds`、`HarvestResult.active_seconds`；`ActionPerformed(wait_segment).wait_seconds` 不属于有效操作。

按同一角色、任务及左闭右开操作区间去重。相同操作不得同时写入两类计时事件；如区间重叠且无法确定唯一来源，校验失败，不相加。T03 尝试与同秒教学进度属于同一操作时，尝试事件承担 `active_seconds`，进度事件不得再次计时。播种、收割分别由其玩法事件承担时间，不再另写同段 `ActionPerformed`。

## 5.4 派对参与与疲劳

派对参与时间独立记录，通过当前参与场次的起止时间计算。

在动态决策模型中，疲劳可以综合有效操作和派对参与。

内部计时器对时间片段进行分类，使相同时间区间在疲劳计算中只贡献一次。

实际派对前等待计入在线占用时间，但不并入有效操作时间。

---

# 六、跨会话行为链示例

## 6.1 地心任务

```text
第一次会话：
LoginRole
TaskStart(T02)
TaskProgress(core_level, 1→2)
TaskProgress(core_level, 2→3)
TaskProgress(core_level, 3→4)
ActionPerformed(task_work_segment)
SessionEnd

第二次会话：
LoginRole
TaskProgress(core_level, 4→5)
TaskProgress(core_level, 5→6)
TaskProgress(core_level, 6→7)
TaskProgress(core_level, 7→8)
TaskComplete(T02)
```

进度及未完成操作贡献跨会话保存。

## 6.2 农场加速

```text
LoginRole
TaskStart(T05)
PlantResult(C-B1)
ActionPerformed(use_acceleration, C-B1)
HarvestResult(C-B1, boost_used=true)
TaskComplete(T05)
```

最后一条任务完成事件以具体场景教学完成条件为依据。

## 6.3 派对等待、提前离场和重试

```text
第一次会话：
LoginRole
TaskStart(T04)
ActionPerformed(wait_segment, 600秒)
PartyMatchStart(P001)
PartyMatchEnd(P001, left)
SessionEnd

第二次会话：
LoginRole
ActionPerformed(wait_segment, 300秒)
PartyMatchStart(P002)
PartyMatchEnd(P002, completed)
TaskComplete(T04)
```

可以据此计算等待、入场、提前离场、跨会话接续及最终完成。

## 6.4 自主探索

```text
LoginRole
TaskStart(T02)
TaskProgress(core_level, 1→2)
ActionPerformed(explore_activity)
TaskProgress(core_level, 2→3)
SessionEnd
```

通过 `ActionPerformed` 记录主线之外的可观察行为，为画像差异和行为路径分析提供事件证据。

---

# 七、通用事件处理接口

## 7.1 模块结构

| 模块 | 功能 |
|---|---|
| 公共事件构建器 | 生成公共字段、事件编号和时间信息 |
| 事件注册表 | 维护十类事件与各自的 Details Schema |
| 动作注册表 | 维护 `ActionPerformed` 的可用操作及目标 |
| 状态验证器 | 校验动作与业务状态 |
| 场景执行器 | 计算行为引起的状态变化 |
| 事件写入器 | 统一验证与原子提交 |
| 事件流验证器 | 校验顺序、关联和重复记录 |

## 7.2 Python 接口参考

```python
"""通用事件处理模块。

提供事件结构验证、场景动作执行、
业务状态更新及标准化日志生成能力。
"""


def execute_and_emit(
    action,
    entity_state,
    scenario,
    event_writer,
):
    """执行业务动作并生成标准化事件。

    Args:
        action: 待执行的业务动作。
        entity_state: 实体当前状态。
        scenario: 场景规则与动作执行接口。
        event_writer: 事件验证及写入组件。

    Returns:
        更新后的实体状态与生成的事件集合。

    Raises:
        InvalidActionError: 当前动作不符合执行条件。
        SchemaValidationError: 事件数据结构校验失败。
    """
    scenario.validate_action(
        action,
        entity_state,
    )

    new_state, event_payloads = scenario.apply_action(
        action,
        entity_state,
    )

    event_writer.commit_validated(
        event_payloads,
        new_state,
    )

    return new_state, event_payloads
```

执行流程：

```text
动作前置条件校验
        ↓
计算状态变化与事件
        ↓
Schema 与业务结果校验
        ↓
原子提交事件和状态
        ↓
返回执行结果
```

---

# 八、自动化验收

## 8.1 原 V1.0 事件测试

| 编号 | 场景 | 预期 |
|---|---|---|
| E01 | 正常登录及退出 | 正确配对 |
| E02 | 在线状态下再次开启重叠会话 | 状态校验失败 |
| E03 | T02 前置任务未完成就开始 | 状态校验失败 |
| E04 | 同一主线任务重复开始 | 重复检测 |
| E05 | 地心 4→5 | 合法 |
| E06 | 地心 4→8 | 进度校验失败 |
| E07 | 未开始 T03 即记录钓鱼进度 | 状态校验失败 |
| E08 | 未满足任务完成条件即完成 | 完成条件校验失败 |
| E09 | 地心操作跨会话继续 | 保留进度及时间 |
| E10 | 不存在的种植轮次使用加速 | 关联校验失败 |
| E11 | 已收割作物再次加速 | 状态校验失败 |
| E12 | 未播种直接收割 | 状态校验失败 |
| E13 | 同轮作物重复收割 | 重复检测 |
| E14 | 离线成熟、重新登录后收割 | 合法 |
| E15 | 收割加速状态与加速事件不一致 | 一致性校验失败 |
| E16 | 未入场即产生派对结束 | 关联校验失败 |
| E17 | 同角色同时参与两场派对 | 状态校验失败 |
| E18 | 派对提前离场后直接完成 T04 | 完成条件校验失败 |
| E19 | 下一会话重新参加派对 | 合法 |
| E20 | 有效操作时间重复累计 | 时间校验失败 |
| E21 | 作物成熟但未实际收割 | 保留未收割状态 |
| E22 | 同秒派对结算及任务完成 | 按事件序号排序 |

## 8.2 V1.1 新增测试

| 编号 | 场景 | 预期 |
|---|---|---|
| E23 | 合法自主探索 | 生成 `ActionPerformed(explore_activity)` |
| E24 | 尚未解锁的探索活动 | 活动资格校验失败 |
| E25 | 600 秒在线等待 | `wait_segment.wait_seconds=600` |
| E26 | 会话剩余 180 秒时等待 | 记录 180 秒合法片段 |
| E27 | 等待跨两次会话 | 分别记录两段等待 |
| E28 | 等待记录计入有效操作时间 | 时间分类校验失败 |
| E29 | 等待时间超过在线会话区间 | 时间区间校验失败 |
| E30 | 相同时间片段重复记录 | 时间重叠校验失败 |
| E31 | D02 自主社交实际入场 | 生成对应派对事件 |
| E32 | D05 提前离场与实际退出 | 先结束派对，再结束会话 |
| E33 | T04 开始至入场包含离线时间 | 经过时间和实际等待分别计算 |
| E34 | 模拟动作结果与原始事件不一致 | 行为状态一致性校验失败 |

## 8.3 V1.2 新增测试

| 编号 | 测试 | 预期结果 |
|---|---|---|
| E35 | 合法 `party_signup` | 通过 Details 和业务状态校验 |
| E36 | 报名目标场次不存在 | 场次关联校验失败 |
| E37 | 报名操作发生在场次开始之后 | 报名资格校验失败 |
| E38 | T04 未开始却生成教学报名 | 任务状态校验失败 |
| E39 | 同角色同时存在两个有效报名 | 状态一致性校验失败 |
| E40 | 有效报名后开场时实际入场 | 报名和入场关联一致 |
| E41 | 入场对局缺少对应场次映射 | 关联校验失败 |
| E42 | 已报名但未实际入场 | 在完整观察条件下推导 `missed` |
| E43 | 迟到入场事件补算 | 重新计算派生参与状态 |
| E44 | 报名成功后直接完成 T04 | 任务完成条件校验失败 |

每次验收保存测试编号、结果、角色、事件及具体错误信息。

---

## 8.4 V1.3 跨场景验收

| 编号 | 测试 | 预期结果 |
|---|---|---|
| E45 | T03 教学成功或失败尝试缺少 `fishing_attempt` | 事件链校验失败 |
| E46 | 自由钓鱼误记为 `explore_activity` 或带 `task_id=T03` | 动作与场景映射校验失败 |
| E47 | T04 未报名时主线推进 | 先产生合法 `party_signup`，不直接入场或完成 |
| E48 | T05 播种、加速、收割分别发生 | 分别记录 `PlantResult`、`ActionPerformed(use_acceleration)`、`HarvestResult` |
| E49 | 同一 T03 钓鱼片段在尝试与进度事件重复计时 | 有效操作时间校验失败 |
| E50 | 同一农场操作片段重复写入玩法事件和通用动作事件 | 有效操作时间校验失败 |
| E51 | 四类有效操作来源互不重叠 | 阶段时间等于唯一片段时长之和 |
| E52 | 场次观察或处理范围不完整却推导 `missed` | 保留待观察状态 |
| E53 | 合法迟到入场事件到达后重算 | 相关报名事实与参与事实更新，历史快照可追溯 |

| E54 | T04 未报名且有合法未来场次，D02 选择主线 | 生成 `party_signup`，不直接入场或完成 |
| E55 | T04 未报名且无合法未来场次 | 报名动作不进入 D02 合法集合 |
| E56 | T04 已报名但尚未开场 | 可选合法等待、自主活动或退出；主线不触发入场和结算 |
| E57 | 已报名场次到达开场时刻 | 调度器独立校验，合格才生成 `PartyMatchStart` |
| E58 | 参与中触发 D05 离场或正常结束时刻 | 分别生成 `PartyMatchEnd(left)` 或 `PartyMatchEnd(completed)` |
| E59 | T05 到达 300 秒提示、D02 未选中农场主线 | 不调用 D03、不生成加速事件 |
| E60 | T05 加速合法且 D02 选中农场主线，D03 使用成功 | 仅实际成功时生成 `ActionPerformed(use_acceleration)` |
| E61 | D03 暂不使用 | 保留道具与作物状态，同一时刻不重复抽样 |
| E62 | D02 执行自由钓鱼或其他已登记探索 | 前者生成 `fishing_attempt`；后者按注册表生成对应事件 |

# 九、与其他规格的关系

## 9.1 已经锁定的内容

- 十类标准事件。
- 对应 Details 字段及基本语义。
- T01—T03 任务进度表达。
- T04 派对结算与任务完成关系。
- T05 农场操作与任务完成关系。
- 六类已登记独立操作：加速、任务操作片段、探索、等待、钓鱼尝试、T04 派对报名。其中 T03 正式运行必须记录钓鱼尝试；正式指标计时和漏斗资格见 `07-05_指标来源与漏斗资格一致性口径_V1.0.md`。
- 等待时间与有效操作时间的独立记录。
- 跨会话状态保留。
- 分层验证、事件状态原子提交及自动化验收。

## 9.2 对应场景配置

T01—T05 的已确认场景规则分别由 `07-04-01`—`07-04-05` 的 V1.1 文件定义，包括 T03 钓鱼尝试、T04 场次与对局映射、T05 成熟和收割，以及 T04/T05 标准化进度。`free_fishing` 的已登记活动目标见 T03。其他自主探索、自主派对、自由种植及其资源和时长规则，只有后续正式注册并启用后才可执行。

上述配置通过场景规则接口供通用事件引擎调用。

---

# 十、阶段结论

V1.3 在 V1.2 的十类事件体系中锁定 T03 尝试事件、T01—T05 动作映射、四类有效操作来源和派对缺席补算资格；T04 成功报名、实际等待、正式入场、提前离场或正常结算继续具有可追溯的原始事件证据。

玩家的主线推进、非主线探索、农场加速、派对等待、提前离场和跨会话继续，均能够形成具有明确语义的事件证据。

实际等待、有效操作、在线时长和派对参与时间分别管理。

本文件是现行事件规格，与 `07-01` 公共字段规格及 `07-03` 动态行为生成规格共同构成后续开发的数据与行为基础。