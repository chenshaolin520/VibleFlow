# M6 - 运行时模块

## 概述

运行时模块是VibeFlow的**核心支撑模块**，负责执行编译后的工作流，管理状态和日志。它是工作流知识包最终落地执行的环节，确保业务流程能够正确运行并产生业务价值。运行时模块的复杂度较高，需要精心设计状态管理、待办机制和规则执行引擎。

## 核心能力

| 能力 | 描述 |
|------|------|
| **状态管理** | 管理工作流实例的状态 |
| **节点执行** | 执行各个节点的业务逻辑 |
| **路径追踪** | 记录流程执行路径 |
| **待办机制** | 管理用户任务的待办事项 |
| **SLA监控** | 监控任务处理时间，触发超时升级 |
| **审计日志** | 记录所有操作和状态变更 |

## 工作流实例状态机

### 实例状态定义

```python
from typing import TypedDict, List, Optional

class WorkflowInstanceState(TypedDict):
    """工作流实例状态"""
    
    # 标识字段
    process_instance_id: str
    workflow_id: str
    
    # 状态字段
    status: str
    current_node: str
    previous_node: Optional[str]
    
    # 时间字段
    created_at: str
    started_at: Optional[str]
    completed_at: Optional[str]
    paused_at: Optional[str]
    
    # 业务数据字段
    business_data: dict
    
    # 路径追踪字段
    path_history: List[dict]
    
    # SLA字段
    sla_info: Optional[dict]
    
    # 上下文字段
    context: Optional[dict]
```

### 状态转换图

```
                          ┌──────────────┐
                          │   created    │
                          └──────┬───────┘
                                 │ start()
                                 ↓
                          ┌──────────────┐
                          │   started    │
                          └──────┬───────┘
                                 │ execute()
                                 ↓
              ┌─────────────────┴─────────────────┐
              ↓                                   ↓
     ┌──────────────┐                   ┌──────────────┐
     │   running    │                   │   paused     │
     └──────┬───────┘                   └──────┬───────┘
            │                                  │
    ┌───────┴───────┐                          │ resume()
    ↓               ↓                          ↓
┌──────────┐ ┌──────────┐          ┌──────────────┐
│completed │ │  failed  │          │   running    │
└──────────┘ └──────────┘          └──────────────┘
```

### 状态转换规则

| 当前状态 | 触发事件 | 目标状态 | 条件 |
|---------|---------|---------|------|
| created | start() | started | 实例已创建 |
| started | execute() | running | 开始执行第一个节点 |
| running | user_task | paused | 遇到用户任务节点 |
| running | complete() | completed | 到达结束节点 |
| running | error() | failed | 执行出错 |
| running | cancel() | cancelled | 用户取消 |
| paused | resume() | running | 待办任务完成 |
| paused | timeout() | failed | SLA超时 |
| paused | cancel() | cancelled | 用户取消 |

### 状态转换实现

```python
class StateTransitionRule:
    """状态转换规则"""
    
    ALLOWED_TRANSITIONS = {
        'created': ['started'],
        'started': ['running', 'failed'],
        'running': ['paused', 'completed', 'cancelled', 'failed'],
        'paused': ['running', 'cancelled', 'failed'],
        'completed': [],
        'cancelled': [],
        'failed': ['running', 'cancelled']
    }
    
    def validate_transition(self, current_state: str, new_state: str) -> bool:
        """验证状态转换是否合法"""
        
        if new_state not in self.ALLOWED_TRANSITIONS.get(current_state, []):
            raise ValueError(
                f"状态转换不允许: {current_state} → {new_state}"
            )
        
        return True
    
    def can_transition(self, current_state: str, new_state: str) -> bool:
        """检查是否可以转换"""
        
        return new_state in self.ALLOWED_TRANSITIONS.get(current_state, [])
```

## 规则执行机制

### 规则执行流程

```
工作流实例启动
    ↓
规则引擎初始化（加载所有规则）
    ↓
进入节点
    ↓
┌──────────────────────────────────────┐
│  规则检查：                          │
│  1. 权限规则检查                     │
│     → 用户是否有权执行此节点？        │
│  2. 数据验证规则检查                 │
│     → 输入数据是否合法？              │
│  3. 资源限制规则检查                 │
│     → 是否超过资源限制？              │
└──────────────────────────────────────┘
    ↓
规则检查通过？
    ├─ 是 → 执行节点
    └─ 否 → 触发错误处理规则
        ↓
执行节点
    ↓
┌──────────────────────────────────────┐
│  规则监控：                          │
│  1. SLA规则监控                     │
│     → 是否超时？                      │
│  2. 错误处理规则监控                 │
│     → 是否发生错误？                  │
└──────────────────────────────────────┘
    ↓
节点完成
    ↓
┌──────────────────────────────────────┐
│  规则匹配：                          │
│  1. 执行路径规则匹配                 │
│     → 下一个节点是什么？              │
│  2. 决策分支规则匹配                 │
│     → 如果是网关，走哪条分支？        │
└──────────────────────────────────────┘
    ↓
记录审计日志
    ↓
是否到达结束节点？
    ├─ 是 → 流程结束
    └─ 否 → 进入下一个节点（循环）
```

### 规则引擎

```python
class RuleEngine:
    """规则引擎"""
    
    def __init__(self, rules):
        self.rules = rules
        self.rule_parser = RuleParser()
        self.rule_matcher = RuleMatcher(rules)
        self.rule_validator = RuleValidator()
    
    def execute_rules(self, phase, context):
        """执行规则"""
        
        if phase == 'entry':
            return self._execute_entry_rules(context)
        elif phase == 'execution':
            return self._execute_execution_rules(context)
        elif phase == 'exit':
            return self._execute_exit_rules(context)
        else:
            return {'status': 'ok', 'errors': []}
    
    def _execute_entry_rules(self, context):
        """执行进入节点前的规则"""
        
        errors = []
        
        # 权限规则检查
        permission_result = self.rule_matcher.match_permission_rule(
            context['user_id'],
            context['required_permission']
        )
        
        if not permission_result:
            errors.append({
                'type': 'permission_denied',
                'message': '用户没有执行此节点的权限'
            })
        
        # 数据验证规则检查
        validation_result = self.rule_matcher.match_validation_rule(
            context['inputs'],
            context['task_id']
        )
        
        if validation_result['errors']:
            errors.extend(validation_result['errors'])
        
        # 资源限制规则检查
        resource_result = self.rule_matcher.match_resource_rule(context)
        
        if resource_result['status'] != 'ok':
            errors.append({
                'type': 'resource_limit',
                'message': resource_result['message']
            })
        
        return {
            'status': 'ok' if not errors else 'error',
            'errors': errors
        }
    
    def _execute_execution_rules(self, context):
        """执行节点执行期间的规则"""
        
        # SLA规则监控
        sla_result = self.rule_matcher.match_sla_rule(
            context['task_id'],
            context['started_at'],
            context['current_time']
        )
        
        if sla_result['status'] == 'escalation_needed':
            self._trigger_escalation(sla_result)
        
        return {'status': 'ok'}
    
    def _execute_exit_rules(self, context):
        """执行节点退出后的规则"""
        
        # 执行路径规则匹配
        next_node = self.rule_matcher.match_execution_rule(
            context['current_node'],
            context['state']
        )
        
        # 决策分支规则匹配
        if context['current_node_type'] == 'exclusive_gateway':
            next_node = self.rule_matcher.match_decision_rule(
                context['current_node'],
                context['state']
            )
        
        # 记录审计日志
        self._record_audit_log(context)
        
        return {
            'status': 'ok',
            'next_node': next_node
        }
```

### 规则匹配器

```python
class RuleMatcher:
    """规则匹配器"""
    
    def __init__(self, rules):
        self.rules = rules
    
    def match_permission_rule(self, user_id, permission):
        """匹配权限规则"""
        
        permission_rules = self.rules.get('permission_rules', [])
        
        for rule in permission_rules:
            if rule.get('role_id') == self._get_user_role(user_id):
                return permission in rule.get('permissions', [])
        
        return False
    
    def match_validation_rule(self, inputs, task_id):
        """匹配数据验证规则"""
        
        validation_rules = self.rules.get('validation_rules', {})
        task_rules = validation_rules.get(task_id, {})
        
        errors = []
        for field_name, field_spec in task_rules.items():
            value = inputs.get(field_name)
            
            if field_spec.get('required') and value is None:
                errors.append({
                    'field': field_name,
                    'error': f"{field_name}是必填项"
                })
            
            # 类型检查
            expected_type = field_spec.get('type')
            if not self._check_type(value, expected_type):
                errors.append({
                    'field': field_name,
                    'error': f"{field_name}类型错误"
                })
        
        return {'valid': not errors, 'errors': errors}
    
    def match_sla_rule(self, task_id, started_at, current_time):
        """匹配SLA规则"""
        
        sla_rules = self.rules.get('sla_rules', [])
        rule = next((r for r in sla_rules if r['task_id'] == task_id), None)
        
        if not rule:
            return {'status': 'ok'}
        
        elapsed = current_time - started_at
        
        if rule.get('exclude_weekends'):
            elapsed = self._exclude_weekends(elapsed)
        
        max_duration = self._parse_duration(rule['max_duration'])
        
        if elapsed > max_duration:
            return {
                'status': 'escalation_needed',
                'escalation_policy': rule.get('escalation_policy', {})
            }
        
        return {'status': 'ok'}
    
    def match_execution_rule(self, current_node, state):
        """匹配执行路径规则"""
        
        connections = self.rules.get('connections', [])
        
        for conn in connections:
            if conn['from'] == current_node:
                if 'condition' not in conn:
                    return conn['to']
                
                if self._evaluate_condition(conn['condition'], state):
                    return conn['to']
        
        return None
```

## 节点执行引擎

### 执行流程

```
获取当前节点
    ↓
执行节点逻辑
    ↓
收集输出数据
    ↓
更新状态
    ↓
确定下一个节点
    ↓
重复直到到达结束节点
```

### 节点执行器

```python
class NodeExecutor:
    """节点执行器"""
    
    def execute(self, node: Node, state: WorkflowInstanceState) -> tuple:
        """执行节点"""
        
        node_type = node.get('type', '')
        
        if node_type == 'start_event':
            return self._execute_start_event(node, state)
        elif node_type == 'end_event':
            return self._execute_end_event(node, state)
        elif node_type == 'user_task':
            return self._execute_user_task(node, state)
        elif node_type == 'service_task':
            return self._execute_service_task(node, state)
        elif node_type == 'exclusive_gateway':
            return self._execute_exclusive_gateway(node, state)
        elif node_type == 'parallel_gateway':
            return self._execute_parallel_gateway(node, state)
        
        raise ValueError(f"未知节点类型: {node_type}")
    
    def _execute_user_task(self, node: Node, state: WorkflowInstanceState) -> tuple:
        """执行用户任务节点"""
        
        # 检查是否有待办记录
        pending_task = self._get_pending_task(state['process_instance_id'], node['node_id'])
        
        if not pending_task:
            # 创建待办
            pending_task = self._create_pending_task(
                process_instance_id=state['process_instance_id'],
                task_id=node['node_id'],
                task_name=node.get('node_name', ''),
                actor=node.get('actor', ''),
                inputs=node.get('inputs', [])
            )
            
            # 发送通知
            self._send_notification(pending_task)
            
            return 'paused', state
        
        # 待办已完成
        if pending_task['status'] == 'completed':
            # 更新状态
            state['business_data'].update(pending_task['outputs'])
            state['path_history'].append({
                'node_id': node['node_id'],
                'timestamp': datetime.now().isoformat(),
                'status': 'completed'
            })
            
            return 'running', state
        
        return 'paused', state
    
    def _execute_service_task(self, node: Node, state: WorkflowInstanceState) -> tuple:
        """执行服务任务节点"""
        
        # 获取工具
        tool = node.get('tool')
        
        if not tool:
            raise ValueError(f"节点 {node['node_id']} 未绑定工具")
        
        # 准备输入参数
        inputs = {}
        input_mapping = node.get('input_mapping', {})
        
        for key, value in input_mapping.items():
            # 解析变量引用 ${process.field}
            if value.startswith('${') and value.endswith('}'):
                field_path = value[2:-1].split('.')
                data = state['business_data']
                for path in field_path:
                    data = data.get(path, {})
                inputs[key] = data
            else:
                inputs[key] = value
        
        # 调用工具
        try:
            outputs = tool(**inputs)
        except Exception as e:
            state['path_history'].append({
                'node_id': node['node_id'],
                'timestamp': datetime.now().isoformat(),
                'status': 'failed',
                'error': str(e)
            })
            
            return 'failed', state
        
        # 更新状态
        output_mapping = node.get('output_mapping', {})
        
        for key, value in output_mapping.items():
            if value.startswith('${') and value.endswith('}'):
                field_path = value[2:-1].split('.')
                _set_nested_field(state['business_data'], field_path, outputs.get(key))
        
        state['path_history'].append({
            'node_id': node['node_id'],
            'timestamp': datetime.now().isoformat(),
            'status': 'completed'
        })
        
        return 'running', state
    
    def _execute_exclusive_gateway(self, node: Node, state: WorkflowInstanceState) -> tuple:
        """执行排他网关"""
        
        decisions = node.get('decisions', [])
        
        for decision in decisions:
            condition = decision.get('condition', '')
            
            # 评估条件表达式
            if self._evaluate_condition(condition, state['business_data']):
                return 'running', {
                    **state,
                    'next_node': decision.get('target', '')
                }
        
        # 未找到匹配条件，使用默认路径
        return 'running', {
            **state,
            'next_node': decisions[-1].get('target', '') if decisions else ''
        }
```

## 待办机制

### 待办任务管理

```python
from typing import Optional

class PendingTaskManager:
    """待办任务管理器"""
    
    def create_task(self, process_instance_id: str, task_id: str, 
                   task_name: str, actor: str, inputs: dict,
                   deadline: Optional[str] = None) -> str:
        """创建待办任务"""
        
        pending_task = {
            'task_id': f"{process_instance_id}_{task_id}",
            'process_instance_id': process_instance_id,
            'task_definition_id': task_id,
            'task_name': task_name,
            'actor': actor,
            'inputs': inputs,
            'deadline': deadline,
            'status': 'pending',
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'outputs': {},
            'comments': []
        }
        
        self._save_pending_task(pending_task)
        
        # 发送通知
        self._send_notification(pending_task)
        
        return pending_task['task_id']
    
    def complete_task(self, task_id: str, outputs: dict, 
                     comment: Optional[str] = None) -> None:
        """完成待办任务"""
        
        pending_task = self._get_pending_task(task_id)
        
        if not pending_task:
            raise ValueError(f"待办任务不存在: {task_id}")
        
        pending_task['status'] = 'completed'
        pending_task['outputs'] = outputs
        pending_task['completed_at'] = datetime.now().isoformat()
        pending_task['updated_at'] = datetime.now().isoformat()
        
        if comment:
            pending_task['comments'].append({
                'author': 'actor',
                'content': comment,
                'timestamp': datetime.now().isoformat()
            })
        
        self._save_pending_task(pending_task)
        
        # 唤醒工作流实例
        self._resume_workflow(pending_task['process_instance_id'])
    
    def reject_task(self, task_id: str, reason: str) -> None:
        """拒绝待办任务"""
        
        pending_task = self._get_pending_task(task_id)
        
        if not pending_task:
            raise ValueError(f"待办任务不存在: {task_id}")
        
        pending_task['status'] = 'rejected'
        pending_task['rejected_at'] = datetime.now().isoformat()
        pending_task['updated_at'] = datetime.now().isoformat()
        pending_task['comments'].append({
            'author': 'actor',
            'content': f"已拒绝: {reason}",
            'timestamp': datetime.now().isoformat()
        })
        
        self._save_pending_task(pending_task)
        
        # 唤醒工作流实例（走拒绝分支）
        self._resume_workflow(pending_task['process_instance_id'], status='rejected')
    
    def get_pending_tasks(self, actor: str) -> list:
        """获取用户的待办任务列表"""
        
        return [t for t in self._get_all_tasks() 
                if t['actor'] == actor and t['status'] == 'pending']
    
    def get_task_history(self, process_instance_id: str) -> list:
        """获取工作流实例的待办任务历史"""
        
        return [t for t in self._get_all_tasks() 
                if t['process_instance_id'] == process_instance_id]
    
    def escalate_task(self, task_id: str, reason: str) -> None:
        """升级待办任务"""
        
        pending_task = self._get_pending_task(task_id)
        
        if not pending_task:
            raise ValueError(f"待办任务不存在: {task_id}")
        
        # 记录升级信息
        pending_task['escalated'] = True
        pending_task['escalated_at'] = datetime.now().isoformat()
        pending_task['updated_at'] = datetime.now().isoformat()
        pending_task['comments'].append({
            'author': 'system',
            'content': f"任务已升级: {reason}",
            'timestamp': datetime.now().isoformat()
        })
        
        self._save_pending_task(pending_task)
        
        # 发送升级通知
        self._send_escalation_notification(pending_task)
```

### 待办任务状态机

```
pending → [completed/rejected/escalated]
```

| 状态 | 含义 |
|------|------|
| pending | 待办任务等待处理 |
| completed | 待办任务已完成 |
| rejected | 待办任务已拒绝 |
| escalated | 待办任务已升级 |

### 待办任务与工作流的交互

```
工作流执行到user_task节点
    ↓
创建待办任务（PendingTaskManager.create_task）
    ↓
发送通知给执行者
    ↓
工作流实例状态变为paused
    ↓
执行者完成/拒绝待办任务
    ↓
PendingTaskManager.complete_task/reject_task
    ↓
唤醒工作流实例（WorkflowInstanceManager.resume_instance）
    ↓
工作流继续执行
```

## SLA监控

### SLA检查机制

```python
class SLAMonitor:
    """SLA监控器"""
    
    def check_sla(self, process_instance_id: str, node_id: str) -> dict:
        """检查节点SLA"""
        
        instance = self._get_instance(process_instance_id)
        node = self._get_node(instance['workflow_id'], node_id)
        
        sla_config = node.get('sla', {})
        max_duration = sla_config.get('max_duration', '')
        
        if not max_duration:
            return {'status': 'ok'}
        
        # 计算预期完成时间
        created_at = instance.get('created_at', '')
        
        # 检查是否超时
        # ...
        
        return {
            'status': 'escalation_needed',
            'current_duration': current_duration,
            'max_duration': max_duration,
            'escalation_policy': sla_config.get('escalation', {})
        }
    
    def trigger_escalation(self, process_instance_id: str, node_id: str) -> None:
        """触发SLA升级"""
        
        instance = self._get_instance(process_instance_id)
        node = self._get_node(instance['workflow_id'], node_id)
        
        sla_config = node.get('sla', {})
        escalation = sla_config.get('escalation', {})
        
        # 发送升级通知
        if escalation.get('notify_manager'):
            self._send_escalation_notification(
                instance_id=process_instance_id,
                node_id=node_id,
                target='manager'
            )
        
        # 创建升级任务
        if escalation.get('create_escalation_task'):
            self._create_escalation_task(
                instance_id=process_instance_id,
                node_id=node_id
            )
```

## 审计日志

### 日志记录

```python
class AuditLogger:
    """审计日志记录器"""
    
    def log(self, process_instance_id: str, action: str, 
           details: dict) -> None:
        """记录审计日志"""
        
        log_entry = {
            'log_id': str(uuid.uuid4()),
            'process_instance_id': process_instance_id,
            'action': action,
            'details': details,
            'timestamp': datetime.now().isoformat(),
            'user': details.get('user', '')
        }
        
        self._save_log(log_entry)
    
    def get_logs(self, process_instance_id: str) -> list:
        """获取工作流实例的审计日志"""
        
        return [log for log in self._get_all_logs() 
                if log['process_instance_id'] == process_instance_id]
```

### 日志类型

| 类型 | 描述 |
|------|------|
| instance_created | 工作流实例创建 |
| instance_started | 工作流实例启动 |
| node_entered | 进入节点 |
| node_completed | 节点完成 |
| node_failed | 节点失败 |
| task_created | 待办任务创建 |
| task_completed | 待办任务完成 |
| sla_violation | SLA违规 |
| escalation_triggered | 升级触发 |
| instance_completed | 工作流实例完成 |

## 工作流实例管理

### 实例管理器

```python
class WorkflowInstanceManager:
    """工作流实例管理器"""
    
    def create_instance(self, workflow_id: str, initial_data: dict) -> str:
        """创建工作流实例"""
        
        process_instance_id = str(uuid.uuid4())
        
        instance = {
            'process_instance_id': process_instance_id,
            'workflow_id': workflow_id,
            'status': 'created',
            'current_node': '',
            'business_data': initial_data,
            'path_history': [],
            'created_at': datetime.now().isoformat()
        }
        
        self._save_instance(instance)
        
        # 记录日志
        self._audit_logger.log(
            process_instance_id=process_instance_id,
            action='instance_created',
            details={
                'workflow_id': workflow_id,
                'initial_data': initial_data
            }
        )
        
        return process_instance_id
    
    def start_instance(self, process_instance_id: str) -> None:
        """启动工作流实例"""
        
        instance = self._get_instance(process_instance_id)
        
        instance['status'] = 'started'
        instance['started_at'] = datetime.now().isoformat()
        instance['current_node'] = self._find_start_node(instance['workflow_id'])
        
        self._save_instance(instance)
        
        # 记录日志
        self._audit_logger.log(
            process_instance_id=process_instance_id,
            action='instance_started',
            details={}
        )
        
        # 开始执行
        self._execute_next_node(process_instance_id)
    
    def resume_instance(self, process_instance_id: str) -> None:
        """恢复工作流实例"""
        
        instance = self._get_instance(process_instance_id)
        
        if instance['status'] != 'paused':
            return
        
        instance['status'] = 'running'
        
        self._save_instance(instance)
        
        # 继续执行
        self._execute_next_node(process_instance_id)
    
    def _execute_next_node(self, process_instance_id: str) -> None:
        """执行下一个节点"""
        
        instance = self._get_instance(process_instance_id)
        node = self._get_node(instance['workflow_id'], instance['current_node'])
        
        # 记录进入节点
        self._audit_logger.log(
            process_instance_id=process_instance_id,
            action='node_entered',
            details={'node_id': instance['current_node']}
        )
        
        # 执行节点
        executor = NodeExecutor()
        new_status, new_state = executor.execute(node, instance)
        
        # 更新实例状态
        instance.update(new_state)
        instance['status'] = new_status
        
        self._save_instance(instance)
        
        # 如果状态是running，继续执行下一个节点
        if new_status == 'running':
            next_node_id = self._find_next_node(instance['workflow_id'], 
                                               instance['current_node'], 
                                               instance['business_data'])
            
            if next_node_id:
                instance['current_node'] = next_node_id
                self._save_instance(instance)
                self._execute_next_node(process_instance_id)
            else:
                # 没有下一个节点，流程结束
                instance['status'] = 'completed'
                instance['completed_at'] = datetime.now().isoformat()
                self._save_instance(instance)
                
                self._audit_logger.log(
                    process_instance_id=process_instance_id,
                    action='instance_completed',
                    details={}
                )
```

## 与其他模块的交互

| 模块 | 交互方式 | 数据传递 |
|------|---------|---------|
| 编译模块 | 接收可执行工作流 | ExecutableWorkflow → 运行 |
| 待办系统 | 管理用户任务 | PendingTask → 待办系统 |
| 通知系统 | 发送通知 | Notification → 通知系统 |

## 核心技术栈

| 技术 | 用途 |
|------|------|
| LangGraph | 图执行引擎 |
| SQLite/PostgreSQL | 状态持久化 |
| Celery | 异步任务处理 |
| Redis | 缓存 |

## 总结

运行时模块是工作流知识包最终落地执行的环节，负责执行编译后的工作流，管理状态和日志。其核心职责包括：

1. **状态管理**：管理工作流实例的完整生命周期（创建→启动→运行→暂停→完成/取消/失败）
2. **节点执行**：执行各个节点的业务逻辑（用户任务、服务任务、网关、事件）
3. **路径追踪**：记录流程执行路径，支持问题排查和审计
4. **待办机制**：管理用户任务的待办事项，支持完成、拒绝、升级操作
5. **规则执行**：在运行时执行权限规则、数据验证规则、SLA规则等
6. **SLA监控**：监控任务处理时间，触发超时升级
7. **审计日志**：记录所有操作和状态变更，确保可追溯性

运行时模块是整个系统的执行引擎，其设计质量直接影响工作流的可靠性和性能。它需要处理并发、异步、容错等复杂场景，是系统中复杂度最高的模块之一。