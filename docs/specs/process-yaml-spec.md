# process.yaml 规范文档

## 概述

process.yaml是工作流知识包的**核心文件**，定义了工作流的结构、活动、网关和连接关系。它是编译层的主要输入，决定了工作流的执行路径。

## 文件结构

```yaml
process:
  process_id: "<流程ID，全局唯一>"
  process_name: "<流程名称>"
  version: "<版本号，格式：x.y.z>"
  description: "<流程描述>"
  
  start_events:
    - event_id: "<开始事件ID>"
      event_type: "message"
      trigger: "<触发方式描述>"
      required_inputs:
        - "<必填输入字段1>"
        - "<必填输入字段2>"
  
  end_events:
    - event_id: "<结束事件ID>"
      event_type: "message"
      description: "<结束事件描述>"
  
  activities:
    - activity_id: "<活动ID>"
      activity_name: "<活动名称>"
      activity_type: "<user_task或service_task>"
      actor: "<执行者角色>"
      description: "<活动描述>"
      inputs:
        <字段名>:
          type: "<数据类型>"
          required: <true或false>
          description: "<字段描述>"
      outputs:
        <字段名>:
          type: "<数据类型>"
          description: "<字段描述>"
      sla:
        max_duration: "<最长处理时间，如：3 days>"
        exclude_weekends: <true或false>
        escalation:
          policy: "<升级策略，如：notify_manager>"
          target_role: "<升级目标角色>"
  
  gateways:
    - gateway_id: "<网关ID>"
      gateway_type: "<exclusive或parallel>"
      name: "<网关名称>"
      decisions:
        - condition: "<条件表达式>"
          target: "<目标节点ID>"
          description: "<条件描述>"
  
  connections:
    - from: "<源节点ID>"
      to: "<目标节点ID>"
      condition: "<可选条件表达式>"
```

## 字段说明

### process层

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| process_id | string | 是 | 流程ID，全局唯一 |
| process_name | string | 是 | 流程名称 |
| version | string | 是 | 版本号，格式：x.y.z |
| description | string | 否 | 流程描述 |

### start_events

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| event_id | string | 是 | 事件ID，唯一 |
| event_type | string | 是 | 事件类型：message |
| trigger | string | 是 | 触发方式描述 |
| required_inputs | list | 否 | 必填输入字段列表 |

### end_events

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| event_id | string | 是 | 事件ID，唯一 |
| event_type | string | 是 | 事件类型：message |
| description | string | 否 | 结束事件描述 |

### activities

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| activity_id | string | 是 | 活动ID，唯一 |
| activity_name | string | 是 | 活动名称 |
| activity_type | string | 是 | user_task（人工任务）或service_task（服务任务） |
| actor | string | 是 | 执行者角色，引用roles.yaml中的角色ID |
| description | string | 否 | 活动描述 |
| inputs | dict | 是 | 输入参数定义 |
| outputs | dict | 是 | 输出参数定义 |
| sla | dict | 否 | SLA配置 |

#### inputs/outputs字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| type | string | 是 | 数据类型：string, number, boolean, date, enum, object, array |
| required | boolean | 否 | 是否必填，默认true |
| description | string | 否 | 字段描述 |
| values | list | 否 | 枚举类型的可选值 |

#### sla字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| max_duration | string | 是 | 最长处理时间，如：1 hour, 3 days, 1 week |
| exclude_weekends | boolean | 否 | 是否排除周末，默认false |
| escalation | dict | 否 | 升级策略 |

#### escalation字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| policy | string | 是 | 升级策略：notify_manager, escalate_to_superior, create_escalation_task |
| target_role | string | 否 | 升级目标角色 |

### gateways

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| gateway_id | string | 是 | 网关ID，唯一 |
| gateway_type | string | 是 | exclusive（排他网关）或parallel（并行网关） |
| name | string | 是 | 网关名称 |
| decisions | list | 是 | 决策规则列表 |

#### decisions字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| condition | string | 是 | 条件表达式，如：amount <= 1000 |
| target | string | 是 | 条件满足时跳转到的节点ID |
| description | string | 否 | 条件描述 |

### connections

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| from | string | 是 | 源节点ID（活动ID、网关ID或事件ID） |
| to | string | 是 | 目标节点ID（活动ID、网关ID或事件ID） |
| condition | string | 否 | 条件表达式，用于条件连接 |

## 数据类型

| 类型 | 说明 | 示例 |
|------|------|------|
| string | 字符串 | "abc" |
| number | 数字 | 123.45 |
| boolean | 布尔值 | true, false |
| date | 日期 | "2026-06-30" |
| enum | 枚举 | "approved", "rejected" |
| object | 对象 | {"key": "value"} |
| array | 数组 | [1, 2, 3] |

## 条件表达式语法

### 支持的运算符

| 运算符 | 说明 | 示例 |
|--------|------|------|
| == | 等于 | status == "submitted" |
| != | 不等于 | status != "approved" |
| > | 大于 | amount > 1000 |
| >= | 大于等于 | amount >= 1000 |
| < | 小于 | amount < 5000 |
| <= | 小于等于 | amount <= 5000 |
| && | 逻辑与 | amount > 1000 && amount <= 5000 |
| \|\| | 逻辑或 | status == "approved" \|\| status == "pending" |
| ! | 逻辑非 | !is_valid |

### 变量引用

条件表达式中可以引用工作流状态中的字段，使用 `${}` 语法：

```yaml
condition: "${process.amount} <= 1000"
```

## 示例

```yaml
process:
  process_id: "wf_expense_approval"
  process_name: "报销审批流程"
  version: "1.0"
  description: "员工报销审批流程，根据金额自动选择审批人"
  
  start_events:
    - event_id: "event_start"
      event_type: "message"
      trigger: "员工提交报销单"
      required_inputs:
        - "employee_id"
        - "amount"
        - "reason"
  
  end_events:
    - event_id: "event_approved"
      event_type: "message"
      description: "审批通过"
    
    - event_id: "event_rejected"
      event_type: "message"
      description: "审批拒绝"
  
  activities:
    - activity_id: "act_submit"
      activity_name: "提交报销单"
      activity_type: "user_task"
      actor: "employee"
      description: "员工填写报销单并提交"
      inputs:
        employee_id:
          type: "string"
          required: true
          description: "员工ID"
        amount:
          type: "number"
          required: true
          description: "报销金额"
        reason:
          type: "string"
          required: true
          description: "报销原因"
      outputs:
        application_id:
          type: "string"
          description: "申请ID"
    
    - activity_id: "act_get_approver"
      activity_name: "获取审批人"
      activity_type: "service_task"
      actor: "system"
      description: "根据员工ID和金额获取审批人"
      inputs:
        employee_id:
          type: "string"
          required: true
        amount:
          type: "number"
          required: true
      outputs:
        approver_id:
          type: "string"
          description: "审批人ID"
        approver_name:
          type: "string"
          description: "审批人姓名"
    
    - activity_id: "act_manager_approval"
      activity_name: "主管审批"
      activity_type: "user_task"
      actor: "direct_manager"
      description: "直接主管审批（金额≤1000元）"
      inputs:
        application_id:
          type: "string"
          required: true
        amount:
          type: "number"
          required: true
        reason:
          type: "string"
          required: true
      outputs:
        approval_result:
          type: "enum"
          description: "审批结果"
          values:
            - "approved"
            - "rejected"
        approval_comment:
          type: "string"
          description: "审批意见"
      sla:
        max_duration: "3 days"
        exclude_weekends: true
        escalation:
          policy: "notify_manager"
          target_role: "department_head"
  
  gateways:
    - gateway_id: "gateway_amount_check"
      gateway_type: "exclusive"
      name: "金额判断"
      decisions:
        - condition: "${process.amount} <= 1000"
          target: "act_manager_approval"
          description: "金额≤1000元，主管审批"
        - condition: "${process.amount} > 1000 && ${process.amount} <= 5000"
          target: "act_department_head_approval"
          description: "金额>1000且≤5000元，部门经理审批"
        - condition: "${process.amount} > 5000"
          target: "act_cfo_approval"
          description: "金额>5000元，财务总监审批"
  
  connections:
    - from: "event_start"
      to: "act_submit"
    
    - from: "act_submit"
      to: "act_get_approver"
    
    - from: "act_get_approver"
      to: "gateway_amount_check"
    
    - from: "act_manager_approval"
      to: "event_approved"
      condition: "${process.approval_result} == 'approved'"
    
    - from: "act_manager_approval"
      to: "event_rejected"
      condition: "${process.approval_result} == 'rejected'"
```

## 验证规则

| 规则 | 说明 |
|------|------|
| process_id唯一性 | 同一知识包中process_id必须唯一 |
| event_id唯一性 | start_events和end_events中的event_id必须唯一 |
| activity_id唯一性 | activities中的activity_id必须唯一 |
| gateway_id唯一性 | gateways中的gateway_id必须唯一 |
| 连接完整性 | connections中的from和to必须存在于events/activities/gateways中 |
| 条件表达式有效性 | condition字段必须是有效的表达式 |
| 角色引用有效性 | actor字段必须引用roles.yaml中定义的角色 |
| 至少一个开始事件 | start_events不能为空 |
| 至少一个结束事件 | end_events不能为空 |

## 版本演进

| 版本 | 变更说明 |
|------|---------|
| 1.0 | 初始版本 |