# 规则体系文档

## 概述

本文档定义了VibeFlow工作流Agent的**规则体系**——即Harness架构中的"指令集与护栏（instructions and guardrails）"。规则体系确保工作流Agent在运行时行为可控、可审计、可预测，是从"实验性AI"到"生产级应用"的关键保障。

## 规则体系架构

### 整体架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         规则体系（Rules System）                        │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐      │
│  │   流程规则层     │  │   约束规则层     │  │   治理规则层     │      │
│  │  (Process)       │  │  (Constraint)    │  │  (Governance)    │      │
│  ├──────────────────┤  ├──────────────────┤  ├──────────────────┤      │
│  │ • 执行路径规则    │  │ • 时间约束规则    │  │ • 权限规则       │      │
│  │ • 决策分支规则    │  │ • 数据验证规则    │  │ • 审计规则       │      │
│  │ • 状态转换规则    │  │ • 错误处理规则    │  │ • 版本管理规则   │      │
│  │                  │  │ • 资源限制规则    │  │ • 评估规则       │      │
│  └────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘      │
│           │                     │                     │                 │
│           └─────────────────────┼─────────────────────┘                 │
│                                 ↓                                       │
│                     ┌──────────────────┐                               │
│                     │   规则引擎层     │                               │
│                     │  (Rule Engine)   │                               │
│                     ├──────────────────┤                               │
│                     │ • 规则解析        │                               │
│                     │ • 规则匹配        │                               │
│                     │ • 规则执行        │                               │
│                     │ • 规则冲突解决    │                               │
│                     └────────┬─────────┘                               │
│                              ↓                                         │
│                     ┌──────────────────┐                               │
│                     │   运行时执行层   │                               │
│                     │  (Runtime)       │                               │
│                     └──────────────────┘                               │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### 规则分类总览

| 规则层 | 规则类型 | 定义文件 | 运行时作用 |
|--------|---------|---------|-----------|
| **流程规则层** | 执行路径规则 | process.yaml | 控制工作流执行顺序 |
| | 决策分支规则 | process.yaml | 控制条件分支走向 |
| | 状态转换规则 | process.yaml | 控制状态流转 |
| **约束规则层** | 时间约束规则 | sla-rules.yaml | 控制超时和升级 |
| | 数据验证规则 | data-schema.json | 控制数据合法性 |
| | 错误处理规则 | tools.yaml | 控制异常处理 |
| | 资源限制规则 | sla-rules.yaml | 控制资源消耗 |
| **治理规则层** | 权限规则 | roles.yaml | 控制访问范围 |
| | 审计规则 | 运行时内置 | 记录操作日志 |
| | 版本管理规则 | CHANGELOG.yaml | 控制变更追踪 |
| | 评估规则 | 运行时内置 | 评估Agent表现 |

---

## 流程规则层

### 1. 执行路径规则

定义工作流的**执行顺序和连接关系**。

#### 规则定义

```yaml
connections:
  - from: "event_start"
    to: "act_submit"
  
  - from: "act_submit"
    to: "act_get_approver"
  
  - from: "act_manager_approval"
    to: "event_approved"
    condition: "${process.approval_result} == 'approved'"
```

#### 规则执行

```python
class ExecutionPathRule:
    def __init__(self, connections):
        self.connections = connections
    
    def find_next_node(self, current_node, state):
        """根据当前节点和状态查找下一个节点"""
        
        for conn in self.connections:
            if conn['from'] != current_node:
                continue
            
            # 无条件连接
            if 'condition' not in conn:
                return conn['to']
            
            # 条件连接
            condition = conn['condition']
            if self._evaluate_condition(condition, state):
                return conn['to']
        
        return None
    
    def _evaluate_condition(self, condition, state):
        """评估条件表达式"""
        
        try:
            expression = condition.replace("${process.", "").replace("}", "")
            return eval(expression, {}, state['business_data'])
        except Exception:
            return False
```

### 2. 决策分支规则

定义工作流的**条件分支逻辑**。

#### 规则定义

```yaml
gateways:
  - gateway_id: "gateway_amount_check"
    gateway_type: "exclusive"
    decisions:
      - condition: "${process.amount} <= 1000"
        target: "act_manager_approval"
      - condition: "${process.amount} > 1000 && ${process.amount} <= 5000"
        target: "act_department_head_approval"
      - condition: "${process.amount} > 5000"
        target: "act_cfo_approval"
```

#### 规则执行

```python
class DecisionBranchRule:
    def __init__(self, gateways):
        self.gateways = gateways
    
    def evaluate_gateway(self, gateway_id, state):
        """评估网关决策"""
        
        gateway = next(g for g in self.gateways if g['gateway_id'] == gateway_id)
        
        for decision in gateway.get('decisions', []):
            if self._evaluate_condition(decision['condition'], state):
                return decision['target']
        
        return None
    
    def validate_decisions(self, gateway_id):
        """验证决策规则的完备性"""
        
        gateway = next(g for g in self.gateways if g['gateway_id'] == gateway_id)
        decisions = gateway.get('decisions', [])
        
        if not decisions:
            return {'valid': False, 'error': '缺少决策规则'}
        
        # 检查是否有默认分支
        has_default = any(d.get('condition') is None for d in decisions)
        
        if not has_default and len(decisions) > 0:
            return {'valid': False, 'error': '缺少默认分支'}
        
        return {'valid': True}
```

### 3. 状态转换规则

定义工作流实例的**状态流转约束**。

#### 规则定义

```python
STATE_TRANSITIONS = {
    'created': ['started'],
    'started': ['running', 'failed'],
    'running': ['paused', 'completed', 'cancelled', 'failed'],
    'paused': ['running', 'cancelled'],
    'completed': [],
    'cancelled': [],
    'failed': ['running', 'cancelled']
}
```

#### 规则执行

```python
class StateTransitionRule:
    def __init__(self):
        self.transitions = STATE_TRANSITIONS
    
    def validate_transition(self, current_state, new_state):
        """验证状态转换是否合法"""
        
        allowed = self.transitions.get(current_state, [])
        
        if new_state not in allowed:
            raise ValueError(
                f"状态转换不允许: {current_state} → {new_state}"
            )
        
        return True
```

---

## 约束规则层

### 1. 时间约束规则（SLA规则）

定义工作流的**时间限制和超时处理**。

#### 规则定义

```yaml
task_rules:
  - task_id: "act_manager_approval"
    max_duration: "3 days"
    exclude_weekends: true
    escalation_policy:
      levels:
        - level: 1
          delay: "24 hours"
          action:
            type: "notify"
            target: "direct_manager"
        - level: 2
          delay: "48 hours"
          action:
            type: "escalate"
            target: "department_head"
```

#### 规则执行

```python
class SLARule:
    def __init__(self, task_rules):
        self.task_rules = task_rules
    
    def check_sla(self, task_id, started_at, current_time):
        """检查SLA是否超时"""
        
        rule = next((r for r in self.task_rules if r['task_id'] == task_id), None)
        
        if not rule:
            return {'status': 'ok'}
        
        # 计算已用时间
        elapsed = current_time - started_at
        
        # 排除周末
        if rule.get('exclude_weekends', False):
            elapsed = self._exclude_weekends(elapsed)
        
        # 解析最大持续时间
        max_duration = self._parse_duration(rule['max_duration'])
        
        # 检查是否超时
        if elapsed > max_duration:
            return self._determine_escalation_level(rule, elapsed, max_duration)
        
        return {'status': 'ok'}
    
    def _determine_escalation_level(self, rule, elapsed, max_duration):
        """确定升级级别"""
        
        policy = rule.get('escalation_policy', {})
        levels = policy.get('levels', [])
        
        for level in reversed(levels):
            level_delay = self._parse_duration(level['delay'])
            if elapsed >= level_delay:
                return {
                    'status': 'escalation_needed',
                    'level': level['level'],
                    'action': level['action'],
                    'elapsed': elapsed,
                    'max_duration': max_duration
                }
        
        return {'status': 'warning'}
```

### 2. 数据验证规则

定义工作流的**输入输出数据约束**。

#### 规则定义

```json
{
  "inputs": {
    "amount": {
      "type": "number",
      "required": true,
      "validation": {
        "min": 0.01,
        "max": 10000,
        "description": "报销金额必须大于0且不超过10000元"
      }
    },
    "expense_type": {
      "type": "enum",
      "validation": {
        "enum": ["travel", "meal", "office_supplies", "other"]
      }
    }
  }
}
```

#### 规则执行

```python
class DataValidationRule:
    def __init__(self, schema):
        self.schema = schema
    
    def validate_inputs(self, inputs):
        """验证输入数据"""
        
        errors = []
        input_schema = self.schema.get('inputs', {})
        
        for field_name, field_spec in input_schema.items():
            value = inputs.get(field_name)
            
            # 必填检查
            if field_spec.get('required', True) and value is None:
                errors.append({
                    'field': field_name,
                    'error': f"{field_name}是必填项",
                    'type': 'required'
                })
                continue
            
            if value is None:
                continue
            
            # 类型检查
            expected_type = field_spec.get('type')
            if not self._check_type(value, expected_type):
                errors.append({
                    'field': field_name,
                    'error': f"{field_name}类型错误，期望{expected_type}",
                    'type': 'type'
                })
            
            # 验证规则检查
            validation = field_spec.get('validation', {})
            field_errors = self._validate_field(value, validation)
            errors.extend([{'field': field_name, **e} for e in field_errors])
        
        return errors
    
    def _validate_field(self, value, validation):
        """验证字段约束"""
        
        errors = []
        
        # 范围检查
        if 'min' in validation and value < validation['min']:
            errors.append({
                'error': f"值小于最小值{validation['min']}",
                'type': 'range'
            })
        
        if 'max' in validation and value > validation['max']:
            errors.append({
                'error': f"值大于最大值{validation['max']}",
                'type': 'range'
            })
        
        # 枚举检查
        if 'enum' in validation and value not in validation['enum']:
            errors.append({
                'error': f"值不在允许的枚举列表中",
                'type': 'enum'
            })
        
        # 正则检查
        if 'pattern' in validation:
            import re
            if not re.match(validation['pattern'], str(value)):
                errors.append({
                    'error': f"值不符合格式要求",
                    'type': 'pattern'
                })
        
        return errors
```

### 3. 错误处理规则

定义工作流的**异常处理策略**。

#### 规则定义

```yaml
tools:
  - tool_id: "tool_get_approver"
    error_handling:
      - error_type: "employee_not_found"
        description: "员工ID不存在"
        business_action: "提示员工重新检查员工ID"
        retry_policy: {"max_retries": 0}
      
      - error_type: "approval_limit_exceeded"
        description: "报销金额超过上限"
        business_action: "提示员工拆分报销单"
        retry_policy: {"max_retries": 0}
```

#### 规则执行

```python
class ErrorHandlingRule:
    def __init__(self, tools_spec):
        self.tools_spec = tools_spec
    
    def handle_error(self, tool_id, error_type, error_details):
        """处理工具调用错误"""
        
        tool_spec = next((t for t in self.tools_spec if t['tool_id'] == tool_id), None)
        
        if not tool_spec:
            return self._default_error_handler(error_type, error_details)
        
        error_handlers = tool_spec.get('error_handling', [])
        handler = next((h for h in error_handlers if h['error_type'] == error_type), None)
        
        if not handler:
            return self._default_error_handler(error_type, error_details)
        
        return {
            'action': handler.get('business_action', ''),
            'retry_policy': handler.get('retry_policy', {}),
            'notify': handler.get('notify', False)
        }
    
    def _default_error_handler(self, error_type, error_details):
        """默认错误处理"""
        
        return {
            'action': f"发生未知错误: {error_type}",
            'retry_policy': {"max_retries": 0},
            'notify': True
        }
```

### 4. 资源限制规则

定义工作流的**资源使用约束**。

#### 规则定义

```yaml
global_rules:
  max_process_duration: "7 days"
  max_concurrent_instances: 1000
  rate_limit:
    requests_per_minute: 100
    burst_limit: 500
```

#### 规则执行

```python
class ResourceLimitRule:
    def __init__(self, global_rules):
        self.global_rules = global_rules
        self.instance_count = 0
        self.request_count = 0
        self.last_reset_time = datetime.now()
    
    def check_concurrent_instances(self):
        """检查并发实例限制"""
        
        max_instances = self.global_rules.get('max_concurrent_instances', 1000)
        
        if self.instance_count >= max_instances:
            raise ResourceLimitError("超过最大并发实例数限制")
        
        return True
    
    def check_rate_limit(self):
        """检查速率限制"""
        
        rate_limit = self.global_rules.get('rate_limit', {})
        rpm = rate_limit.get('requests_per_minute', 100)
        burst = rate_limit.get('burst_limit', 500)
        
        now = datetime.now()
        elapsed = (now - self.last_reset_time).total_seconds()
        
        # 每分钟重置计数
        if elapsed >= 60:
            self.request_count = 0
            self.last_reset_time = now
        
        if self.request_count >= burst:
            raise RateLimitError("超过突发请求限制")
        
        self.request_count += 1
        return True
```

---

## 治理规则层

### 1. 权限规则

定义工作流的**访问控制和操作权限**。

#### 规则定义

```yaml
role_definitions:
  - role_id: "employee"
    permissions:
      - "workflow.start"
      - "workflow.view"
      - "task.execute"
  
  - role_id: "cfo"
    permissions:
      - "workflow.start"
      - "workflow.view"
      - "workflow.cancel"
      - "task.execute"
      - "data.read"
      - "data.write"

actor_mappings:
  - role_id: "employee"
    mapping_type: "direct"
    mapping_rule: "${process.employee_id}"
  
  - role_id: "direct_manager"
    mapping_type: "manager"
    mapping_rule: "manager_of:${process.employee_id}"
```

#### 规则执行

```python
class PermissionRule:
    def __init__(self, role_definitions, actor_mappings):
        self.role_definitions = role_definitions
        self.actor_mappings = actor_mappings
    
    def check_permission(self, user_id, permission):
        """检查用户是否具有指定权限"""
        
        # 获取用户角色
        roles = self._get_user_roles(user_id)
        
        # 检查权限
        for role_id in roles:
            role = next((r for r in self.role_definitions if r['role_id'] == role_id), None)
            
            if role and permission in role.get('permissions', []):
                return True
            
            # 检查继承权限
            for parent_id in role.get('inherits_from', []):
                if self._check_parent_permission(parent_id, permission):
                    return True
        
        return False
    
    def _check_parent_permission(self, parent_id, permission):
        """检查父角色权限"""
        
        parent = next((r for r in self.role_definitions if r['role_id'] == parent_id), None)
        
        if not parent:
            return False
        
        if permission in parent.get('permissions', []):
            return True
        
        for grandparent_id in parent.get('inherits_from', []):
            if self._check_parent_permission(grandparent_id, permission):
                return True
        
        return False
```

### 2. 审计规则

定义工作流的**操作记录和追溯机制**。

#### 规则定义

```python
AUDIT_EVENTS = {
    'instance_created': {'level': 'info', 'record': True},
    'instance_started': {'level': 'info', 'record': True},
    'node_entered': {'level': 'debug', 'record': True},
    'node_completed': {'level': 'debug', 'record': True},
    'node_failed': {'level': 'error', 'record': True},
    'task_created': {'level': 'info', 'record': True},
    'task_completed': {'level': 'info', 'record': True},
    'sla_violation': {'level': 'warning', 'record': True},
    'permission_denied': {'level': 'error', 'record': True},
    'instance_completed': {'level': 'info', 'record': True}
}
```

#### 规则执行

```python
class AuditRule:
    def __init__(self):
        self.events = AUDIT_EVENTS
    
    def log_event(self, event_type, details):
        """记录审计事件"""
        
        event_spec = self.events.get(event_type)
        
        if not event_spec or not event_spec.get('record'):
            return
        
        log_entry = {
            'log_id': str(uuid.uuid4()),
            'event_type': event_type,
            'level': event_spec.get('level', 'info'),
            'details': details,
            'timestamp': datetime.now().isoformat(),
            'user': details.get('user', '')
        }
        
        self._persist_log(log_entry)
    
    def get_audit_logs(self, process_instance_id):
        """获取工作流实例的审计日志"""
        
        return [log for log in self._get_all_logs() 
                if log['details'].get('process_instance_id') == process_instance_id]
```

### 3. 版本管理规则

定义工作流的**版本控制和变更追踪**。

#### 规则定义

```yaml
version: "1.0.1"
changelog:
  - version: "1.0.1"
    date: "2026-06-30"
    changes:
      - type: "fix"
        description: "修复审批金额判断逻辑"
        affected_files:
          - "process.yaml"
```

#### 规则执行

```python
class VersionRule:
    def __init__(self, changelog):
        self.changelog = changelog
    
    def validate_version_upgrade(self, current_version, new_version):
        """验证版本升级是否合法"""
        
        current_parts = [int(p) for p in current_version.split('.')]
        new_parts = [int(p) for p in new_version.split('.')]
        
        # 检查主版本号
        if new_parts[0] > current_parts[0]:
            return {'valid': True, 'type': 'major'}
        
        # 检查次版本号
        if new_parts[0] == current_parts[0] and new_parts[1] > current_parts[1]:
            return {'valid': True, 'type': 'minor'}
        
        # 检查修订号
        if new_parts[0] == current_parts[0] and \
           new_parts[1] == current_parts[1] and \
           new_parts[2] > current_parts[2]:
            return {'valid': True, 'type': 'patch'}
        
        return {'valid': False, 'error': '版本号不合法'}
```

### 4. 评估规则

定义工作流的**性能评估和改进机制**。

#### 规则定义

```python
EVALUATION_METRICS = {
    'completion_rate': {'target': 0.95, 'weight': 0.3},
    'average_duration': {'target': 48, 'unit': 'hours', 'weight': 0.2},
    'sla_compliance_rate': {'target': 0.9, 'weight': 0.2},
    'user_satisfaction': {'target': 4.5, 'unit': 'score', 'weight': 0.2},
    'error_rate': {'target': 0.05, 'weight': 0.1}
}
```

#### 规则执行

```python
class EvaluationRule:
    def __init__(self, metrics):
        self.metrics = metrics
    
    def evaluate_performance(self, workflow_id, period='last_month'):
        """评估工作流性能"""
        
        results = {}
        total_score = 0
        
        for metric_name, metric_spec in self.metrics.items():
            actual_value = self._get_metric_value(workflow_id, metric_name, period)
            target_value = metric_spec['target']
            weight = metric_spec['weight']
            
            # 计算单项得分
            score = min(actual_value / target_value, 1) if metric_name != 'error_rate' else \
                    max(1 - actual_value / target_value, 0)
            
            results[metric_name] = {
                'actual': actual_value,
                'target': target_value,
                'score': score,
                'weight': weight
            }
            
            total_score += score * weight
        
        results['overall_score'] = total_score
        
        return results
```

---

## 规则引擎层

### 规则解析器

```python
class RuleParser:
    """规则解析器"""
    
    def parse_process_rules(self, process_yaml):
        """解析流程规则"""
        
        process_data = yaml.safe_load(process_yaml)
        
        return {
            'connections': process_data.get('connections', []),
            'gateways': process_data.get('gateways', []),
            'activities': process_data.get('activities', [])
        }
    
    def parse_constraint_rules(self, sla_yaml, data_schema_json, tools_yaml):
        """解析约束规则"""
        
        sla_data = yaml.safe_load(sla_yaml)
        schema_data = json.loads(data_schema_json)
        tools_data = yaml.safe_load(tools_yaml)
        
        return {
            'sla_rules': sla_data.get('task_rules', []),
            'validation_rules': schema_data.get('inputs', {}),
            'error_handling_rules': tools_data.get('tools', [])
        }
    
    def parse_governance_rules(self, roles_yaml):
        """解析治理规则"""
        
        roles_data = yaml.safe_load(roles_yaml)
        
        return {
            'permission_rules': roles_data.get('role_definitions', []),
            'actor_mappings': roles_data.get('actor_mappings', [])
        }
```

### 规则匹配器

```python
class RuleMatcher:
    """规则匹配器"""
    
    def __init__(self, rules):
        self.rules = rules
    
    def match_execution_rule(self, current_node, state):
        """匹配执行路径规则"""
        
        connections = self.rules.get('connections', [])
        
        for conn in connections:
            if conn['from'] == current_node:
                if 'condition' not in conn:
                    return conn
                
                if self._evaluate_condition(conn['condition'], state):
                    return conn
        
        return None
    
    def match_decision_rule(self, gateway_id, state):
        """匹配决策分支规则"""
        
        gateways = self.rules.get('gateways', [])
        gateway = next((g for g in gateways if g['gateway_id'] == gateway_id), None)
        
        if not gateway:
            return None
        
        for decision in gateway.get('decisions', []):
            if self._evaluate_condition(decision['condition'], state):
                return decision
        
        return None
    
    def match_sla_rule(self, task_id):
        """匹配SLA规则"""
        
        sla_rules = self.rules.get('sla_rules', [])
        return next((r for r in sla_rules if r['task_id'] == task_id), None)
```

### 规则冲突解决

```python
class RuleConflictResolver:
    """规则冲突解决器"""
    
    def __init__(self):
        self.priority_order = [
            'governance',    # 治理规则优先级最高
            'constraint',    # 约束规则次之
            'process'        # 流程规则最低
        ]
    
    def resolve_conflict(self, rules):
        """解决规则冲突"""
        
        conflicts = []
        
        # 检查权限规则与流程规则的冲突
        for rule in rules['process']:
            if self._check_permission_conflict(rule, rules['governance']):
                conflicts.append({
                    'type': 'permission_conflict',
                    'rule': rule
                })
        
        # 检查SLA规则与资源规则的冲突
        for rule in rules['constraint']['sla_rules']:
            if self._check_resource_conflict(rule, rules['constraint']):
                conflicts.append({
                    'type': 'resource_conflict',
                    'rule': rule
                })
        
        if conflicts:
            # 按照优先级解决冲突
            resolved = self._resolve_by_priority(conflicts)
            return {'conflicts': conflicts, 'resolved': resolved}
        
        return {'conflicts': [], 'resolved': []}
```

---

## 规则执行流程图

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

---

## 规则验证

### 验证规则列表

| 验证项 | 规则 | 错误类型 |
|--------|------|---------|
| 流程完整性 | 所有节点必须有入边和出边 | incomplete_flow |
| 决策完备性 | 排他网关必须有默认分支 | incomplete_decision |
| 权限一致性 | 角色权限必须存在于权限定义中 | invalid_permission |
| 数据一致性 | 输入输出字段必须在数据模型中定义 | invalid_field |
| 时间合理性 | SLA时间必须大于0 | invalid_duration |
| 循环检测 | 流程不能有死循环 | infinite_loop |

### 验证执行

```python
class RuleValidator:
    """规则验证器"""
    
    def validate_all_rules(self, rules):
        """验证所有规则"""
        
        errors = []
        
        # 验证流程规则
        errors.extend(self._validate_process_rules(rules.get('process', {})))
        
        # 验证约束规则
        errors.extend(self._validate_constraint_rules(rules.get('constraint', {})))
        
        # 验证治理规则
        errors.extend(self._validate_governance_rules(rules.get('governance', {})))
        
        # 检查规则冲突
        conflicts = self._check_conflicts(rules)
        errors.extend(conflicts)
        
        return errors
    
    def _validate_process_rules(self, process_rules):
        """验证流程规则"""
        
        errors = []
        connections = process_rules.get('connections', [])
        activity_ids = {a['activity_id'] for a in process_rules.get('activities', [])}
        
        # 检查连接完整性
        for conn in connections:
            if conn['from'] not in activity_ids and conn['from'] != 'start':
                errors.append({
                    'field': f'connections[*].from',
                    'error': f"连接起点 '{conn['from']}' 不存在",
                    'type': 'incomplete_flow'
                })
        
        return errors
```

### 共创对话模块中的规则验证

共创对话模块采用**Validation Gate**三层验证机制，在规则生成阶段就确保数据质量：

```
第1层：Schema验证（Pydantic）
    ↓ 验证通过
第2层：一致性验证（跨文件引用检查）
    ↓ 验证通过
第3层：编译预演（Dry-run）
    ↓ 验证通过
输出结构化业务知识给编译层
```

详细实现请参考[共创对话模块文档](file:///Users/account/Desktop/VibeFlow/docs/modules/01-collaborative-dialogue.md)中的Validation Gate章节。

---

## 规则与Harness的对应关系

### 规则体系与Harness七层架构

| Harness层 | 规则类型 | 对应文件 |
|-----------|---------|---------|
| **L1 信息边界层** | 数据验证规则 | data-schema.json |
| **L2 工具系统层** | 错误处理规则 | tools.yaml |
| **L3 执行编排层** | 执行路径规则、决策分支规则 | process.yaml |
| **L4 反馈与验证层** | 评估规则 | 运行时内置 |
| **L5 安全与约束层** | 权限规则、资源限制规则 | roles.yaml, sla-rules.yaml |
| **L6 可观测性层** | 审计规则 | 运行时内置 |
| **L7 治理与评估层** | 版本管理规则、评估规则 | CHANGELOG.yaml |

### 规则作为Harness的核心

> **Harness是模型运行所依赖的指令集与护栏**

在VibeFlow中：
- **指令集** = 流程规则（告诉Agent做什么、怎么做）
- **护栏** = 约束规则 + 治理规则（告诉Agent不能做什么、必须遵守什么）

业务专家通过自然语言描述业务需求，系统自动生成规则体系，规则体系构成了工作流Agent的Harness底座。

### 共创对话模块与Harness的关系

共创对话模块是**规则生成的源头**，通过以下机制确保规则质量：

| 机制 | Harness作用 |
|------|------------|
| **Validation Gate** | 在规则生成阶段验证规则的完整性和一致性 |
| **Completeness Checklist** | 确保所有规则都被收集 |
| **自动修正机制** | 验证失败时自动修复规则 |
| **增量更新机制** | 支持规则的逐步完善 |

---

## 总结

规则体系是VibeFlow工作流Agent的**核心控制机制**，涵盖三个层次：

1. **流程规则层**：定义执行路径和决策逻辑
2. **约束规则层**：定义时间、数据、错误和资源约束
3. **治理规则层**：定义权限、审计、版本和评估规则

这些规则通过规则引擎在运行时执行，确保工作流Agent行为可控、可审计、可预测。业务专家无需编写代码，只需用自然语言描述业务需求，系统自动生成完整的规则体系。

**关键保障**：共创对话模块的Validation Gate三层验证机制，在规则生成阶段就确保数据质量，为编译层提供可靠的输入。