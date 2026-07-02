# events.yaml 规范文档

## 概述

events.yaml定义了工作流的**事件与触发器**，包括启动事件、定时器事件和信号事件。它决定了工作流如何被触发和响应外部事件。

## 文件结构

```yaml
events:
  version: "1.0"
  
  start_events:
    - event_id: "<事件ID>"
      event_type: "<事件类型>"
      trigger: "<触发方式>"
      description: "<事件描述>"
      required_inputs:
        - "<输入字段>"
  
  timer_events:
    - event_id: "<事件ID>"
      event_type: "timer"
      timer_type: "<定时器类型>"
      cron_expression: "<Cron表达式>"
      duration: "<持续时间>"
      description: "<事件描述>"
  
  signal_events:
    - event_id: "<事件ID>"
      event_type: "signal"
      signal_name: "<信号名称>"
      description: "<事件描述>"
      expected_payload:
        <字段名>:
          type: "<数据类型>"
          description: "<字段描述>"
```

## 字段说明

### start_events

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| event_id | string | 是 | 事件ID，唯一 |
| event_type | string | 是 | 事件类型：message |
| trigger | string | 是 | 触发方式描述 |
| description | string | 否 | 事件描述 |
| required_inputs | list | 否 | 必填输入字段列表 |

### timer_events

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| event_id | string | 是 | 事件ID，唯一 |
| event_type | string | 是 | timer |
| timer_type | string | 是 | cron或duration |
| cron_expression | string | 条件 | Cron表达式，当timer_type为cron时必填 |
| duration | string | 条件 | 持续时间，当timer_type为duration时必填 |
| description | string | 否 | 事件描述 |

### signal_events

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| event_id | string | 是 | 事件ID，唯一 |
| event_type | string | 是 | signal |
| signal_name | string | 是 | 信号名称 |
| description | string | 否 | 事件描述 |
| expected_payload | dict | 否 | 预期负载结构 |

## 定时器类型

### Cron表达式

```yaml
timer_type: "cron"
cron_expression: "0 9 * * MON-FRI"  # 每周一到周五早上9点
```

### 持续时间

```yaml
timer_type: "duration"
duration: "1 hour"  # 延迟1小时
```

持续时间格式：
- `X minutes` - X分钟
- `X hours` - X小时
- `X days` - X天
- `X weeks` - X周

## 示例

```yaml
events:
  version: "1.0"
  
  start_events:
    - event_id: "event_employee_submit"
      event_type: "message"
      trigger: "员工提交报销申请"
      description: "员工通过系统提交报销申请时触发"
      required_inputs:
        - "employee_id"
        - "amount"
        - "reason"
    
    - event_id: "event_manager_create"
      event_type: "message"
      trigger: "经理创建报销单"
      description: "经理为员工创建报销单时触发"
      required_inputs:
        - "employee_id"
        - "amount"
        - "reason"
  
  timer_events:
    - event_id: "timer_reminder"
      event_type: "timer"
      timer_type: "duration"
      duration: "24 hours"
      description: "审批超过24小时未处理，发送提醒"
    
    - event_id: "timer_daily_summary"
      event_type: "timer"
      timer_type: "cron"
      cron_expression: "0 18 * * MON-FRI"
      description: "每天下午6点生成审批汇总报告"
  
  signal_events:
    - event_id: "signal_approval_cancelled"
      event_type: "signal"
      signal_name: "approval_cancelled"
      description: "审批被取消时触发"
      expected_payload:
        application_id:
          type: "string"
          description: "申请ID"
        cancelled_by:
          type: "string"
          description: "取消人"
    
    - event_id: "signal_urgent_request"
      event_type: "signal"
      signal_name: "urgent_request"
      description: "紧急请求信号"
      expected_payload:
        application_id:
          type: "string"
          description: "申请ID"
        priority:
          type: "enum"
          description: "优先级"
          values:
            - "high"
            - "critical"
```

## 验证规则

| 规则 | 说明 |
|------|------|
| event_id唯一性 | 所有事件的event_id必须唯一 |
| timer_type有效性 | timer_type必须是cron或duration |
| Cron表达式有效性 | cron_expression必须是有效的Cron表达式 |
| duration格式有效性 | duration必须是有效的持续时间格式 |
| required_inputs一致性 | required_inputs必须与data-schema.json中的字段匹配 |