# sla-rules.yaml 规范文档

## 概述

sla-rules.yaml定义了工作流的**时间约束和升级策略**，确保业务流程在规定时间内完成。它是运行时SLA监控的核心配置。

## 文件结构

```yaml
sla_rules:
  version: "1.0"
  
  business_calendars:
    - calendar_id: "<日历ID>"
      calendar_name: "<日历名称>"
      description: "<日历描述>"
      working_days:
        - "MON"
        - "TUE"
        - "WED"
        - "THU"
        - "FRI"
      working_hours:
        start: "09:00"
        end: "18:00"
      holidays:
        - date: "2026-01-01"
          name: "元旦"
        - date: "2026-02-17"
          name: "春节"
  
  global_rules:
    max_process_duration: "<全局最长流程时间>"
    exclude_weekends: <true或false>
    exclude_holidays: <true或false>
    calendar_ref: "<引用的日历ID>"
  
  task_rules:
    - task_id: "<任务ID，引用process.yaml中的activity_id>"
      max_duration: "<最长处理时间>"
      exclude_weekends: <true或false>
      exclude_holidays: <true或false>
      calendar_ref: "<引用的日历ID>"
      escalation_policy:
        policy_type: "<升级策略类型>"
        levels:
          - level: <级别>
            delay: "<延迟时间>"
            action:
              type: "<动作类型>"
              target: "<目标>"
              message: "<消息模板>"
```

## 字段说明

### business_calendars

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| calendar_id | string | 是 | 日历ID，唯一 |
| calendar_name | string | 是 | 日历名称 |
| description | string | 否 | 日历描述 |
| working_days | list | 是 | 工作日，如：MON, TUE, WED, THU, FRI |
| working_hours | dict | 是 | 工作时间 |
| holidays | list | 否 | 节假日列表 |

#### working_hours

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| start | string | 是 | 开始时间，格式：HH:MM |
| end | string | 是 | 结束时间，格式：HH:MM |

#### holidays

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| date | string | 是 | 日期，格式：YYYY-MM-DD |
| name | string | 是 | 节假日名称 |

### global_rules

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| max_process_duration | string | 是 | 全局最长流程时间 |
| exclude_weekends | boolean | 否 | 是否排除周末，默认false |
| exclude_holidays | boolean | 否 | 是否排除节假日，默认false |
| calendar_ref | string | 否 | 引用的日历ID |

### task_rules

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| task_id | string | 是 | 任务ID，引用process.yaml中的activity_id |
| max_duration | string | 是 | 最长处理时间 |
| exclude_weekends | boolean | 否 | 是否排除周末，默认false |
| exclude_holidays | boolean | 否 | 是否排除节假日，默认false |
| calendar_ref | string | 否 | 引用的日历ID |
| escalation_policy | dict | 否 | 升级策略 |

#### escalation_policy

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| policy_type | string | 是 | 升级策略类型：escalate_to_superior, notify_manager, auto_escalate |
| levels | list | 是 | 升级级别列表 |

#### levels

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| level | integer | 是 | 升级级别，从1开始 |
| delay | string | 是 | 延迟时间，如：1 hour, 2 days |
| action | dict | 是 | 升级动作 |

#### action

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| type | string | 是 | 动作类型：notify, create_task, escalate |
| target | string | 是 | 目标角色或用户 |
| message | string | 否 | 消息模板 |

## 时间格式

| 格式 | 示例 | 说明 |
|------|------|------|
| X minutes | 30 minutes | X分钟 |
| X hours | 2 hours | X小时 |
| X days | 3 days | X天 |
| X weeks | 1 week | X周 |

## 示例

```yaml
sla_rules:
  version: "1.0"
  
  business_calendars:
    - calendar_id: "calendar_default"
      calendar_name: "工作日历"
      description: "标准工作日历"
      working_days:
        - "MON"
        - "TUE"
        - "WED"
        - "THU"
        - "FRI"
      working_hours:
        start: "09:00"
        end: "18:00"
      holidays:
        - date: "2026-01-01"
          name: "元旦"
        - date: "2026-02-17"
          name: "春节"
        - date: "2026-05-01"
          name: "劳动节"
        - date: "2026-10-01"
          name: "国庆节"
  
  global_rules:
    max_process_duration: "7 days"
    exclude_weekends: true
    exclude_holidays: true
    calendar_ref: "calendar_default"
  
  task_rules:
    - task_id: "act_manager_approval"
      max_duration: "3 days"
      exclude_weekends: true
      exclude_holidays: true
      calendar_ref: "calendar_default"
      escalation_policy:
        policy_type: "escalate_to_superior"
        levels:
          - level: 1
            delay: "24 hours"
            action:
              type: "notify"
              target: "direct_manager"
              message: "您有一条审批待办已超过24小时，请尽快处理。申请ID：${process.application_id}"
          - level: 2
            delay: "48 hours"
            action:
              type: "escalate"
              target: "department_head"
              message: "员工${process.employee_id}的报销申请(${process.application_id})审批超时，请您处理。"
    
    - task_id: "act_department_head_approval"
      max_duration: "2 days"
      exclude_weekends: true
      exclude_holidays: true
      calendar_ref: "calendar_default"
      escalation_policy:
        policy_type: "notify_manager"
        levels:
          - level: 1
            delay: "12 hours"
            action:
              type: "notify"
              target: "department_head"
              message: "您有一条审批待办已超过12小时，请尽快处理。"
    
    - task_id: "act_cfo_approval"
      max_duration: "1 day"
      exclude_weekends: false
      exclude_holidays: false
      escalation_policy:
        policy_type: "auto_escalate"
        levels:
          - level: 1
            delay: "6 hours"
            action:
              type: "notify"
              target: "ceo"
              message: "财务总监审批超时，申请ID：${process.application_id}"
```

## 验证规则

| 规则 | 说明 |
|------|------|
| calendar_id唯一性 | business_calendars中的calendar_id必须唯一 |
| task_id有效性 | task_rules中的task_id必须引用process.yaml中的activity_id |
| calendar_ref有效性 | calendar_ref必须引用business_calendars中的calendar_id |
| working_days有效性 | working_days必须是有效的星期缩写 |
| working_hours有效性 | start和end必须是有效的时间格式 |
| levels有序性 | levels必须按级别递增排序 |
| delay有效性 | delay必须是有效的时间格式 |