# 编译映射规则文档

## 概述

本文档定义了从知识包元素到运行时组件的**编译映射规则**。这些规则确保工作流知识包能够被正确编译为可执行的工作流。

## 映射规则总览

| 知识包文件 | 运行时组件 | 映射方式 |
|-----------|-----------|---------|
| process.yaml | 工作流图结构 | 直接映射 |
| events.yaml | 事件触发器 | 注册到事件总线 |
| sla-rules.yaml | SLA监控规则 | 注册到监控器 |
| data-schema.json | 状态定义 | 生成State类型 |
| roles.yaml | 权限控制 | 注册到权限管理器 |
| tools.yaml | 工具实现 | 注入到服务任务节点 |
| knowledge.md | 业务知识 | 存储到知识库 |

## process.yaml 映射规则

### start_event → StartNode

```yaml
# YAML定义
start_events:
  - event_id: "event_start"
    event_type: "message"
    trigger: "员工提交报销单"
```

```python
# 运行时组件
class StartNode:
    node_id = "event_start"
    node_type = "start_event"
    trigger = "员工提交报销单"
    
    def execute(self, state):
        # 设置初始状态
        state['status'] = 'running'
        state['current_node'] = self._find_next_node()
        return state
```

### end_event → EndNode

```yaml
# YAML定义
end_events:
  - event_id: "event_approved"
    event_type: "message"
    description: "审批通过"
```

```python
# 运行时组件
class EndNode:
    node_id = "event_approved"
    node_type = "end_event"
    description = "审批通过"
    
    def execute(self, state):
        # 设置结束状态
        state['status'] = 'completed'
        state['completed_at'] = datetime.now().isoformat()
        return state
```

### activity (user_task) → UserTaskNode

```yaml
# YAML定义
activities:
  - activity_id: "act_manager_approval"
    activity_name: "主管审批"
    activity_type: "user_task"
    actor: "direct_manager"
    inputs:
      application_id:
        type: "string"
        required: true
    outputs:
      approval_result:
        type: "enum"
        values: ["approved", "rejected"]
```

```python
# 运行时组件
class UserTaskNode:
    node_id = "act_manager_approval"
    node_type = "user_task"
    actor = "direct_manager"
    inputs = [{"name": "application_id", "type": "string", "required": true}]
    outputs = [{"name": "approval_result", "type": "enum", "values": ["approved", "rejected"]}]
    
    def execute(self, state):
        # 创建待办任务
        pending_task = PendingTaskManager.create_task(
            process_instance_id=state['process_instance_id'],
            task_id=self.node_id,
            task_name=self.activity_name,
            actor=self.actor,
            inputs=self._extract_inputs(state)
        )
        
        # 发送通知
        NotificationManager.send(
            user_id=pending_task['actor'],
            message=f"您有一条审批待办：{pending_task['task_name']}"
        )
        
        # 暂停流程
        state['status'] = 'paused'
        return state
    
    def resume(self, state, outputs):
        # 更新状态
        state['business_data'].update(outputs)
        state['status'] = 'running'
        state['current_node'] = self._find_next_node(state)
        return state
```

### activity (service_task) → ServiceTaskNode

```yaml
# YAML定义
activities:
  - activity_id: "act_get_approver"
    activity_name: "获取审批人"
    activity_type: "service_task"
    actor: "system"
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
```

```python
# 运行时组件
class ServiceTaskNode:
    node_id = "act_get_approver"
    node_type = "service_task"
    tool = ToolImplementation()  # 从tools.yaml注入
    input_mapping = {"employee_id": "${process.employee_id}", "amount": "${process.amount}"}
    output_mapping = {"current_approver_id": "${tool.approver_id}"}
    
    def execute(self, state):
        # 准备输入参数
        inputs = {}
        for param_name, mapping in self.input_mapping.items():
            value = self._resolve_mapping(mapping, state)
            inputs[param_name] = value
        
        # 调用工具
        outputs = self.tool(**inputs)
        
        # 更新状态
        for field_name, mapping in self.output_mapping.items():
            value = self._resolve_mapping(mapping, {"tool": outputs})
            state['business_data'][field_name] = value
        
        state['current_node'] = self._find_next_node(state)
        return state
```

### gateway (exclusive) → ConditionalEdge

```yaml
# YAML定义
gateways:
  - gateway_id: "gateway_amount_check"
    gateway_type: "exclusive"
    name: "金额判断"
    decisions:
      - condition: "${process.amount} <= 1000"
        target: "act_manager_approval"
        description: "金额≤1000元，主管审批"
      - condition: "${process.amount} > 5000"
        target: "act_cfo_approval"
        description: "金额>5000元，财务总监审批"
```

```python
# 运行时组件
class ConditionalEdge:
    edge_id = "edge_gateway_amount_check_act_manager_approval"
    from_node = "gateway_amount_check"
    to_node = "act_manager_approval"
    condition = "${process.amount} <= 1000"
    
    def evaluate(self, state):
        # 解析条件表达式
        expression = self.condition.replace("${process.", "").replace("}", "")
        return eval(expression, {}, state['business_data'])
```

### gateway (parallel) → ParallelEdge

```yaml
# YAML定义
gateways:
  - gateway_id: "gateway_parallel"
    gateway_type: "parallel"
    name: "并行处理"
```

```python
# 运行时组件
class ParallelEdge:
    edge_id = "edge_gateway_parallel"
    from_node = "gateway_parallel"
    to_nodes = ["act_task1", "act_task2", "act_task3"]
    
    def execute(self, state):
        # 同时触发多个路径
        futures = []
        for node_id in self.to_nodes:
            future = asyncio.create_task(self._execute_node(node_id, state))
            futures.append(future)
        
        # 等待所有路径完成
        results = await asyncio.gather(*futures)
        
        # 合并结果
        for result in results:
            state['business_data'].update(result)
        
        state['current_node'] = self._find_next_node(state)
        return state
```

### connection → DirectEdge

```yaml
# YAML定义
connections:
  - from: "event_start"
    to: "act_submit"
```

```python
# 运行时组件
class DirectEdge:
    edge_id = "edge_event_start_act_submit"
    from_node = "event_start"
    to_node = "act_submit"
    
    def execute(self, state):
        state['current_node'] = self.to_node
        return state
```

## events.yaml 映射规则

### timer_event → TimerTrigger

```yaml
# YAML定义
timer_events:
  - event_id: "timer_daily_summary"
    event_type: "timer"
    timer_type: "cron"
    cron_expression: "0 18 * * MON-FRI"
```

```python
# 运行时组件
class TimerTrigger:
    event_id = "timer_daily_summary"
    trigger_type = "cron"
    cron_expression = "0 18 * * MON-FRI"
    
    def register(self):
        # 注册到调度器
        scheduler.add_job(
            func=self._trigger_workflow,
            trigger='cron',
            **self._parse_cron(self.cron_expression)
        )
    
    def _trigger_workflow(self):
        # 创建工作流实例
        WorkflowInstanceManager.create_instance(
            workflow_id="wf_daily_summary",
            initial_data={}
        )
```

### signal_event → SignalHandler

```yaml
# YAML定义
signal_events:
  - event_id: "signal_approval_cancelled"
    event_type: "signal"
    signal_name: "approval_cancelled"
    expected_payload:
      application_id:
        type: "string"
```

```python
# 运行时组件
class SignalHandler:
    event_id = "signal_approval_cancelled"
    signal_name = "approval_cancelled"
    
    def register(self):
        # 注册到事件总线
        EventBus.subscribe(self.signal_name, self._handle_signal)
    
    def _handle_signal(self, payload):
        # 查找相关工作流实例
        instance = WorkflowInstanceManager.find_by_application_id(
            payload['application_id']
        )
        
        # 更新状态
        instance['status'] = 'cancelled'
        WorkflowInstanceManager.save(instance)
```

## sla-rules.yaml 映射规则

### task_rules → SLARule

```yaml
# YAML定义
task_rules:
  - task_id: "act_manager_approval"
    max_duration: "3 days"
    exclude_weekends: true
    escalation_policy:
      policy_type: "escalate_to_superior"
      levels:
        - level: 1
          delay: "24 hours"
          action:
            type: "notify"
            target: "direct_manager"
```

```python
# 运行时组件
class SLARule:
    task_id = "act_manager_approval"
    max_duration = timedelta(days=3)
    exclude_weekends = True
    escalation_policy = {
        "policy_type": "escalate_to_superior",
        "levels": [
            {
                "level": 1,
                "delay": timedelta(hours=24),
                "action": {"type": "notify", "target": "direct_manager"}
            }
        ]
    }
    
    def check(self, process_instance):
        # 计算已用时间
        elapsed = datetime.now() - process_instance['started_at']
        
        # 排除周末
        if self.exclude_weekends:
            elapsed = self._exclude_weekends(elapsed)
        
        # 检查是否超时
        if elapsed > self.max_duration:
            self._trigger_escalation(process_instance)
    
    def _trigger_escalation(self, process_instance):
        for level in self.escalation_policy['levels']:
            # 检查是否达到升级级别
            if elapsed >= level['delay']:
                self._execute_action(level['action'], process_instance)
```

## data-schema.json 映射规则

### inputs/outputs/state → StateType

```json
{
  "inputs": {
    "employee_id": {"type": "string", "required": true},
    "amount": {"type": "number", "required": true}
  },
  "outputs": {
    "application_id": {"type": "string"},
    "final_status": {"type": "enum", "values": ["approved", "rejected"]}
  },
  "state": {
    "current_approver_id": {"type": "string", "default": ""}
  }
}
```

```python
# 运行时组件
class WorkflowState(TypedDict):
    # 流程级别字段
    workflow_id: str
    process_instance_id: str
    status: str
    current_node: str
    
    # 输入字段
    employee_id: str
    amount: float
    
    # 输出字段
    application_id: str
    final_status: Literal["approved", "rejected"]
    
    # 状态字段
    current_approver_id: str = ""
```

## roles.yaml 映射规则

### role_definitions → Role

```yaml
# YAML定义
role_definitions:
  - role_id: "employee"
    role_name: "员工"
    permissions:
      - "workflow.start"
      - "workflow.view"
```

```python
# 运行时组件
class Role:
    role_id = "employee"
    role_name = "员工"
    permissions = ["workflow.start", "workflow.view"]
    parents = []
    
    def has_permission(self, permission):
        # 检查权限
        if permission in self.permissions:
            return True
        
        # 检查父角色权限
        for parent in self.parents:
            if parent.has_permission(permission):
                return True
        
        return False
```

### actor_mappings → ActorResolver

```yaml
# YAML定义
actor_mappings:
  - role_id: "direct_manager"
    mapping_type: "manager"
    mapping_rule: "manager_of:${process.employee_id}"
```

```python
# 运行时组件
class ActorResolver:
    role_id = "direct_manager"
    mapping_type = "manager"
    mapping_rule = "manager_of:${process.employee_id}"
    
    def resolve(self, state):
        # 解析映射规则
        employee_id = state['business_data']['employee_id']
        
        # 获取上级
        manager = HRSystem.get_manager(employee_id)
        
        return manager['user_id']
```

## tools.yaml 映射规则

### tools → ToolImplementation

```yaml
# YAML定义
tools:
  - tool_id: "tool_get_approver"
    tool_name: "获取审批人"
    development_status: "implemented"
```

```python
# 运行时组件
class ToolImplementation:
    tool_id = "tool_get_approver"
    implementation = None  # 技术同学实现后注入
    
    def __call__(self, **kwargs):
        if not self.implementation:
            # 使用Mock实现
            return self._mock_implementation(**kwargs)
        
        return self.implementation(**kwargs)
    
    def _mock_implementation(self, **kwargs):
        # 返回模拟数据
        return {
            "approver_id": "MOCK_APPROVER_ID",
            "approver_name": "模拟审批人"
        }
```

### workflow_tool_bindings → ToolBinding

```yaml
# YAML定义
workflow_tool_bindings:
  - task_id: "act_get_approver"
    tool_id: "tool_get_approver"
    input_mapping:
      employee_id: "${process.employee_id}"
    output_mapping:
      current_approver_id: "${tool.approver_id}"
```

```python
# 运行时组件
class ToolBinding:
    task_id = "act_get_approver"
    tool_id = "tool_get_approver"
    input_mapping = {"employee_id": "${process.employee_id}"}
    output_mapping = {"current_approver_id": "${tool.approver_id}"}
    
    def bind(self, task_node, tool):
        # 绑定工具到任务节点
        task_node.tool = tool
        task_node.input_mapping = self.input_mapping
        task_node.output_mapping = self.output_mapping
```

## 编译流程

```
知识包文件
    ↓
解析阶段
    ├─ 解析process.yaml → 节点和边定义
    ├─ 解析events.yaml → 事件触发器定义
    ├─ 解析sla-rules.yaml → SLA规则定义
    ├─ 解析data-schema.json → 状态定义
    ├─ 解析roles.yaml → 角色定义
    ├─ 解析tools.yaml → 工具定义
    └─ 解析knowledge.md → 业务知识
    ↓
映射阶段
    ├─ 节点映射 → 创建Node实例
    ├─ 边映射 → 创建Edge实例
    ├─ 事件映射 → 注册触发器
    ├─ SLA映射 → 注册监控规则
    ├─ 状态映射 → 生成State类型
    ├─ 角色映射 → 注册权限
    └─ 工具映射 → 注入工具实现
    ↓
验证阶段
    ├─ 节点完整性检查
    ├─ 边有效性检查
    ├─ 权限一致性检查
    └─ 工具绑定检查
    ↓
输出阶段
    └─ 生成ExecutableWorkflow
```

## 验证规则

| 规则 | 说明 |
|------|------|
| 节点完整性 | 所有引用的节点必须存在 |
| 边有效性 | 边的from和to必须是有效的节点ID |
| 权限一致性 | 角色的权限必须存在于权限定义中 |
| 工具绑定检查 | 任务绑定的工具必须存在且已实现 |
| 状态类型检查 | 状态定义必须与数据模型一致 |