# 报销审批流程 - Demo演示文档

## 概述

本文档展示了一个完整的**报销审批流程**Demo，演示VibeFlow如何通过自然语言对话生成工作流知识包，并编译运行。

## 演示目标

1. 展示业务专家如何通过自然语言描述业务流程
2. 展示AI如何自动生成结构化工作流知识包
3. 展示工作流如何编译并运行
4. 展示待办机制和人机交互
5. 展示Mock工具机制

## 演示场景

### 业务描述

> "我需要一个报销审批流程。员工提交报销单，系统根据金额自动选择审批人：金额≤1000元由直接主管审批，金额>1000且≤5000元由部门经理审批，金额>5000元由财务总监审批。审批通过后流程结束，审批拒绝则通知员工。"

## 步骤1：共创对话

### 对话过程

**AI**: 您好！我来帮您创建业务工作流。请告诉我流程的名称和起点？

**业务专家**: 流程名称是"报销审批流程"，起点是员工提交报销单。

**AI**: 已记录基本信息。接下来请描述流程中的主要步骤？

**业务专家**: 员工提交报销单 → 系统获取审批人 → 根据金额判断审批人 → 审批 → 结束。

**AI**: 已识别以下活动：
1. 提交报销单（员工）
2. 获取审批人（系统）
3. 主管审批（直接主管）
4. 部门经理审批（部门经理）
5. 财务总监审批（财务总监）

请问金额判断规则是什么？

**业务专家**: 金额≤1000元由主管审批，>1000且≤5000由部门经理审批，>5000由财务总监审批。

**AI**: 已记录金额判断规则。每个步骤需要什么输入输出？

**业务专家**: 
- 提交报销单：输入员工ID、金额、原因；输出申请ID
- 获取审批人：输入员工ID、金额；输出审批人ID、姓名
- 审批：输入申请ID、金额、原因；输出审批结果、审批意见

**AI**: 已记录输入输出。审批需要多久处理？

**业务专家**: 主管3天，部门经理2天，财务总监1天。超时需要通知上级。

**AI**: 已记录SLA规则。流程需要与哪些外部系统交互？

**业务专家**: 需要调用OA系统获取审批人信息，需要发送通知。

**AI**: 已识别2个工具需求。工作流已生成，是否需要调整？

**业务专家**: 不需要，生成吧。

### 对话结果

系统自动生成7个知识包文件：
1. process.yaml - 核心流程定义
2. events.yaml - 事件触发器
3. sla-rules.yaml - SLA规则
4. data-schema.json - 数据模型
5. roles.yaml - 角色定义
6. tools.yaml - 工具清单（2个工具，状态为pending）
7. knowledge.md - 业务知识

## 步骤2：知识包文件

### process.yaml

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
      required_inputs: ["employee_id", "amount", "reason"]
  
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
      inputs:
        employee_id: {type: "string", required: true}
        amount: {type: "number", required: true}
        reason: {type: "string", required: true}
      outputs:
        application_id: {type: "string"}
    
    - activity_id: "act_get_approver"
      activity_name: "获取审批人"
      activity_type: "service_task"
      actor: "system"
      inputs:
        employee_id: {type: "string", required: true}
        amount: {type: "number", required: true}
      outputs:
        approver_id: {type: "string"}
        approver_name: {type: "string"}
    
    - activity_id: "act_manager_approval"
      activity_name: "主管审批"
      activity_type: "user_task"
      actor: "direct_manager"
      inputs:
        application_id: {type: "string", required: true}
        amount: {type: "number", required: true}
        reason: {type: "string", required: true}
      outputs:
        approval_result: {type: "enum", values: ["approved", "rejected"]}
        approval_comment: {type: "string"}
      sla:
        max_duration: "3 days"
        exclude_weekends: true
    
    - activity_id: "act_department_head_approval"
      activity_name: "部门经理审批"
      activity_type: "user_task"
      actor: "department_head"
      inputs:
        application_id: {type: "string", required: true}
        amount: {type: "number", required: true}
      outputs:
        approval_result: {type: "enum", values: ["approved", "rejected"]}
      sla:
        max_duration: "2 days"
        exclude_weekends: true
    
    - activity_id: "act_cfo_approval"
      activity_name: "财务总监审批"
      activity_type: "user_task"
      actor: "cfo"
      inputs:
        application_id: {type: "string", required: true}
        amount: {type: "number", required: true}
      outputs:
        approval_result: {type: "enum", values: ["approved", "rejected"]}
      sla:
        max_duration: "1 day"
        exclude_weekends: false
  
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
    - from: "act_department_head_approval"
      to: "event_approved"
      condition: "${process.approval_result} == 'approved'"
    - from: "act_department_head_approval"
      to: "event_rejected"
      condition: "${process.approval_result} == 'rejected'"
    - from: "act_cfo_approval"
      to: "event_approved"
      condition: "${process.approval_result} == 'approved'"
    - from: "act_cfo_approval"
      to: "event_rejected"
      condition: "${process.approval_result} == 'rejected'"
```

### tools.yaml

```yaml
tool_manifest:
  manifest_version: "1.0"
  workflow_id: "wf_expense_approval"
  generated_at: "2026-06-30T10:00:00Z"
  generated_by: "共创Agent"
  
  tools:
    - tool_id: "tool_get_approver"
      tool_name: "获取审批人"
      tool_category: "system_integration"
      business_description: "根据员工ID和金额获取审批人信息"
      business_inputs:
        - name: "employee_id"
          label: "员工ID"
          type: "string"
          required: true
        - name: "amount"
          label: "金额"
          type: "number"
          required: true
      business_outputs:
        - name: "approver_id"
          label: "审批人ID"
          type: "string"
        - name: "approver_name"
          label: "审批人姓名"
          type: "string"
      development_status: "pending"
    
    - tool_id: "tool_send_notification"
      tool_name: "发送通知"
      tool_category: "notification"
      business_inputs:
        - name: "user_id"
          type: "string"
          required: true
        - name: "message"
          type: "string"
          required: true
      business_outputs:
        - name: "sent"
          type: "boolean"
      development_status: "pending"
  
  workflow_tool_bindings:
    - task_id: "act_get_approver"
      tool_id: "tool_get_approver"
      input_mapping:
        employee_id: "${process.employee_id}"
        amount: "${process.amount}"
      output_mapping:
        approver_id: "${tool.approver_id}"
        approver_name: "${tool.approver_name}"
```

## 步骤3：编译

编译模块将知识包编译为可执行工作流：

```
编译过程：
1. 解析process.yaml → 创建6个节点、9条边
2. 解析tools.yaml → 发现2个pending工具，自动生成Mock实现
3. 生成State定义 → WorkflowState类型
4. 验证完整性 → 通过
5. 输出ExecutableWorkflow
```

## 步骤4：运行

### 启动工作流

```python
# 创建工作流实例
workflow = ExecutableWorkflow.from_file("workflow-kit")
instance = workflow.create_instance({
    "employee_id": "EMP001",
    "amount": 800,
    "reason": "差旅费"
})

# 启动流程
instance.start()
```

### 执行过程

```
1. 进入act_submit节点
   - 创建待办任务：员工EMP001提交报销单
   - 流程暂停，等待员工操作

2. 员工完成提交
   - 输出：application_id = "APP001"
   - 流程继续

3. 进入act_get_approver节点
   - 调用Mock工具获取审批人
   - Mock返回：approver_id = "MGR001", approver_name = "模拟主管"
   - 更新状态：current_approver_id = "MGR001"

4. 进入gateway_amount_check节点
   - 评估条件：800 <= 1000 → 满足
   - 跳转到act_manager_approval

5. 进入act_manager_approval节点
   - 创建待办任务：主管MGR001审批
   - 流程暂停，等待主管操作

6. 主管完成审批
   - 输出：approval_result = "approved", approval_comment = "同意"
   - 流程继续

7. 进入event_approved节点
   - 设置状态为completed
   - 流程结束
```

### 执行日志

```
2026-06-30 10:00:00 - instance_created - 工作流实例创建
2026-06-30 10:00:01 - instance_started - 工作流实例启动
2026-06-30 10:00:02 - node_entered - 进入节点：act_submit
2026-06-30 10:00:03 - task_created - 创建待办：提交报销单
2026-06-30 10:00:10 - task_completed - 待办完成：提交报销单
2026-06-30 10:00:11 - node_completed - 节点完成：act_submit
2026-06-30 10:00:12 - node_entered - 进入节点：act_get_approver
2026-06-30 10:00:13 - tool_called - 调用工具：tool_get_approver (Mock)
2026-06-30 10:00:14 - node_completed - 节点完成：act_get_approver
2026-06-30 10:00:15 - node_entered - 进入节点：gateway_amount_check
2026-06-30 10:00:16 - condition_evaluated - 条件：800 <= 1000 → true
2026-06-30 10:00:17 - node_entered - 进入节点：act_manager_approval
2026-06-30 10:00:18 - task_created - 创建待办：主管审批
2026-06-30 10:01:00 - task_completed - 待办完成：主管审批
2026-06-30 10:01:01 - node_completed - 节点完成：act_manager_approval
2026-06-30 10:01:02 - node_entered - 进入节点：event_approved
2026-06-30 10:01:03 - instance_completed - 工作流实例完成
```

## 步骤5：技术同学实现真实工具

工具清单作为业务-技术交接契约：

1. **工具1：获取审批人**
   - 业务描述：根据员工ID和金额获取审批人信息
   - 技术实现：调用OA系统API获取员工组织架构信息
   - 开发状态：pending → in_progress → implemented → integrated

2. **工具2：发送通知**
   - 业务描述：向指定用户发送通知消息
   - 技术实现：调用企业通知系统API
   - 开发状态：pending → in_progress → implemented → integrated

### 实现回注

技术同学完成实现后，更新tools.yaml：

```yaml
tools:
  - tool_id: "tool_get_approver"
    development_status: "integrated"
    developer_assigned: "zhangsan"
    implementation_details:
      skill_path: "oa_system/approver.py"
      function_name: "get_approver"
      api_endpoint: "https://oa.example.com/api/v1/employees/{employee_id}/manager"
```

## 演示效果

### 时间线

| 阶段 | 时间 | 活动 |
|------|------|------|
| 对话开始 | 0:00 | AI引导业务专家描述流程 |
| 知识包生成 | 3:00 | 自动生成7个文件 |
| 编译运行 | 3:30 | 工作流编译完成，开始运行 |
| 员工提交 | 4:00 | 员工提交报销单 |
| 系统处理 | 4:05 | 自动获取审批人 |
| 主管审批 | 4:10 | 主管完成审批 |
| 流程结束 | 4:15 | 审批通过，流程结束 |

### 关键特性展示

| 特性 | 展示方式 |
|------|---------|
| 自然语言共创 | 对话过程演示 |
| 结构化沉淀 | 展示7个知识包文件 |
| Mock工具 | 工具未实现时流程仍能运行 |
| 待办机制 | 员工和主管的待办任务 |
| 条件分支 | 根据金额自动选择审批人 |
| SLA监控 | 超时自动升级 |

## 总结

通过这个Demo，展示了VibeFlow的核心价值：
1. **业务专家无需编程**：用自然语言描述业务流程
2. **知识结构化沉淀**：自动生成7个文件的完整知识包
3. **快速验证**：Mock工具机制让流程先跑起来
4. **业务-技术协作**：工具清单作为标准化交接契约
5. **完整闭环**：从创建到运行的完整流程