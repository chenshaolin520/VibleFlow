# tools.yaml 规范文档

## 概述

tools.yaml定义了工作流的**工具清单**，作为业务-技术交接契约。业务专家描述工具需求，技术同学拿到清单后开发实现。

## 文件结构

```yaml
tool_manifest:
  manifest_version: "1.0"
  workflow_id: "<流程ID>"
  workflow_name: "<流程名称>"
  generated_at: "<生成时间>"
  generated_by: "<生成来源>"
  
  tools:
    - tool_id: "<工具ID>"
      tool_name: "<工具名称>"
      tool_category: "<工具类别>"
      business_description: "<业务描述>"
      business_inputs:
        - name: "<输入参数名>"
          label: "<显示标签>"
          description: "<参数描述>"
          business_type: "<业务类型>"
          required: <true或false>
          business_rules:
            - "<业务规则>"
      business_outputs:
        - name: "<输出参数名>"
          label: "<显示标签>"
          description: "<参数描述>"
          business_type: "<业务类型>"
          possible_values:
            - "<可选值>"
      expected_behavior:
        - "<预期行为>"
      error_handling:
        - error_type: "<错误类型>"
          description: "<错误描述>"
          business_action: "<业务处理动作>"
      development_status: "<开发状态>"
      developer_assigned: "<分配的开发者>"
      implementation_notes: "<实现备注>"
      integration_details:
        target_system: "<目标系统>"
        api_endpoint: "<API端点>"
        authentication: "<认证方式>"
        data_source: "<数据源>"
  
  workflow_tool_bindings:
    - task_id: "<任务ID>"
      tool_id: "<工具ID>"
      input_mapping:
        <工具参数名>: "${process.<字段名>}"
      output_mapping:
        <流程字段名>: "${tool.<工具输出名>}"
```

## 字段说明

### tool_manifest

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| manifest_version | string | 是 | 清单版本号 |
| workflow_id | string | 是 | 流程ID，与process.yaml中的process_id对应 |
| workflow_name | string | 是 | 流程名称 |
| generated_at | string | 是 | 生成时间，ISO格式 |
| generated_by | string | 是 | 生成来源，如：共创Agent |

### tools

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| tool_id | string | 是 | 工具ID，唯一 |
| tool_name | string | 是 | 工具名称 |
| tool_category | string | 是 | 工具类别：system_integration, calculation, validation, notification |
| business_description | string | 是 | 业务描述，详细说明工具的业务用途 |
| business_inputs | list | 是 | 业务输入参数列表 |
| business_outputs | list | 是 | 业务输出参数列表 |
| expected_behavior | list | 是 | 预期行为列表 |
| error_handling | list | 否 | 错误处理列表 |
| development_status | string | 是 | 开发状态：pending, in_progress, implemented, tested, integrated, deprecated |
| developer_assigned | string | 否 | 分配的开发者 |
| implementation_notes | string | 否 | 实现备注 |
| integration_details | dict | 否 | 集成详情 |

#### business_inputs

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| name | string | 是 | 参数名 |
| label | string | 是 | 显示标签 |
| description | string | 是 | 参数描述 |
| business_type | string | 是 | 业务类型 |
| required | boolean | 否 | 是否必填，默认true |
| business_rules | list | 否 | 业务规则列表 |

#### business_outputs

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| name | string | 是 | 参数名 |
| label | string | 是 | 显示标签 |
| description | string | 是 | 参数描述 |
| business_type | string | 是 | 业务类型 |
| possible_values | list | 否 | 可选值列表 |

#### error_handling

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| error_type | string | 是 | 错误类型 |
| description | string | 是 | 错误描述 |
| business_action | string | 是 | 业务处理动作 |

#### integration_details

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| target_system | string | 是 | 目标系统名称 |
| api_endpoint | string | 否 | API端点 |
| authentication | string | 否 | 认证方式 |
| data_source | string | 否 | 数据源 |

### workflow_tool_bindings

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| task_id | string | 是 | 任务ID，引用process.yaml中的activity_id |
| tool_id | string | 是 | 工具ID，引用tools中的tool_id |
| input_mapping | dict | 是 | 输入映射，将流程字段映射到工具参数 |
| output_mapping | dict | 是 | 输出映射，将工具输出映射到流程字段 |

## 工具类别

| 类别 | 说明 | 示例 |
|------|------|------|
| system_integration | 系统集成 | 调用OA系统API |
| calculation | 计算 | 金额计算 |
| validation | 验证 | 数据验证 |
| notification | 通知 | 发送邮件/短信 |

## 开发状态

| 状态 | 含义 | 操作 |
|------|------|------|
| pending | 等待开发 | 分配开发者 |
| in_progress | 开发中 | 更新进度 |
| implemented | 已实现 | 提交测试 |
| tested | 已测试 | 集成到工作流 |
| integrated | 已集成 | 可正常使用 |
| deprecated | 已废弃 | 删除或替换 |

## 示例

```yaml
tool_manifest:
  manifest_version: "1.0"
  workflow_id: "wf_expense_approval"
  workflow_name: "报销审批流程"
  generated_at: "2026-06-30T10:00:00Z"
  generated_by: "共创Agent"
  
  tools:
    - tool_id: "tool_get_approver"
      tool_name: "获取审批人"
      tool_category: "system_integration"
      business_description: |
        根据员工ID和报销金额，获取对应的审批人信息。
        业务规则：
        - 金额≤1000元：由直接主管审批
        - 金额>1000且≤5000元：由部门经理审批
        - 金额>5000元：由财务总监审批
        
      business_inputs:
        - name: "employee_id"
          label: "员工ID"
          description: "提交报销的员工ID"
          business_type: "员工身份标识"
          required: true
        
        - name: "amount"
          label: "报销金额"
          description: "报销单金额（单位：元）"
          business_type: "金额"
          required: true
          business_rules:
            - "金额必须大于0"
            - "单次报销上限10000元"
        
      business_outputs:
        - name: "approver_id"
          label: "审批人ID"
          description: "负责审批的人员ID"
          business_type: "人员身份标识"
        
        - name: "approver_name"
          label: "审批人姓名"
          description: "负责审批的人员姓名"
          business_type: "人员姓名"
        
        - name: "approver_role"
          label: "审批人角色"
          description: "审批人在组织中的角色"
          business_type: "角色"
          possible_values:
            - "direct_manager"
            - "department_head"
            - "cfo"
        
      expected_behavior:
        - "当金额≤1000时，返回直接主管信息"
        - "当金额>1000且≤5000时，返回部门经理信息"
        - "当金额>5000时，返回财务总监信息"
        
      error_handling:
        - error_type: "employee_not_found"
          description: "员工ID不存在"
          business_action: "提示员工重新检查员工ID"
        
        - error_type: "approval_limit_exceeded"
          description: "报销金额超过上限"
          business_action: "提示员工拆分报销单"
        
      development_status: "pending"
      developer_assigned: ""
      
      implementation_notes: |
        需要调用OA系统API获取员工的直接主管和部门信息。
        根据金额判断审批层级后，返回对应的审批人。
        
      integration_details:
        target_system: "OA系统"
        api_endpoint: "待确认"
        authentication: "待确认"
        data_source: "员工组织架构数据库"
    
    - tool_id: "tool_send_notification"
      tool_name: "发送通知"
      tool_category: "notification"
      business_description: |
        向指定用户发送通知消息。
        
      business_inputs:
        - name: "user_id"
          label: "用户ID"
          description: "接收通知的用户ID"
          business_type: "人员身份标识"
          required: true
        
        - name: "message_type"
          label: "消息类型"
          description: "通知类型"
          business_type: "枚举"
          required: true
          possible_values:
            - "email"
            - "sms"
            - "system"
        
        - name: "title"
          label: "消息标题"
          description: "通知标题"
          business_type: "文本"
          required: true
        
        - name: "content"
          label: "消息内容"
          description: "通知内容"
          business_type: "文本"
          required: true
        
      business_outputs:
        - name: "sent"
          label: "发送状态"
          description: "是否发送成功"
          business_type: "布尔值"
        
        - name: "message_id"
          label: "消息ID"
          description: "发送的消息ID"
          business_type: "标识"
        
      expected_behavior:
        - "根据message_type选择通知渠道"
        - "发送成功返回sent=true"
        - "发送失败返回sent=false，并记录错误信息"
        
      error_handling:
        - error_type: "user_not_found"
          description: "用户ID不存在"
          business_action: "记录错误日志，不中断流程"
        
        - error_type: "channel_unavailable"
          description: "通知渠道不可用"
          business_action: "尝试其他可用渠道"
        
      development_status: "implemented"
      developer_assigned: "zhangsan"
      
      implementation_notes: |
        已实现，支持邮件和系统消息两种渠道。
        SMS渠道待开发。
        
      integration_details:
        target_system: "企业通知系统"
        api_endpoint: "https://notify.example.com/api/v1/send"
        authentication: "API Key"
        data_source: "通知系统数据库"
  
  workflow_tool_bindings:
    - task_id: "act_get_approver"
      tool_id: "tool_get_approver"
      input_mapping:
        employee_id: "${process.employee_id}"
        amount: "${process.amount}"
      output_mapping:
        current_approver_id: "${tool.approver_id}"
        current_approver_name: "${tool.approver_name}"
        current_approver_role: "${tool.approver_role}"
    
    - task_id: "act_send_approval_notification"
      tool_id: "tool_send_notification"
      input_mapping:
        user_id: "${process.current_approver_id}"
        message_type: "system"
        title: "审批通知"
        content: "您有一条报销审批待办，请及时处理。申请ID：${process.application_id}"
      output_mapping:
        notification_sent: "${tool.sent}"
        notification_message_id: "${tool.message_id}"
```

## 验证规则

| 规则 | 说明 |
|------|------|
| tool_id唯一性 | tools中的tool_id必须唯一 |
| task_id有效性 | workflow_tool_bindings中的task_id必须引用process.yaml中的activity_id |
| tool_id有效性 | workflow_tool_bindings中的tool_id必须引用tools中的tool_id |
| input_mapping有效性 | input_mapping中的键必须是工具的business_inputs中的name |
| output_mapping有效性 | output_mapping中的键必须是数据模型中的字段 |
| development_status有效性 | development_status必须是支持的状态 |