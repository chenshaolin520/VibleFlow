# M1 - 共创对话模块

## 概述

共创对话模块是VibeFlow的**核心竞争力模块**，负责引导业务专家通过多轮对话描述业务流程，收集业务知识。业务专家只需用自然语言描述业务，无需理解任何技术概念。

本模块采用**Claude SDK + 极简Agent Loop + Validation Gate**架构，既保持对话的灵活性，又确保输出的稳定性和可靠性。

## 核心能力

| 能力 | 描述 |
|------|------|
| **引导式对话** | AI主动提问，逐步引导业务专家描述业务流程 |
| **结构化提取** | 将自然语言描述转化为结构化数据 |
| **完整性检查** | 自动检测缺失的信息并补充提问 |
| **即时反馈** | 每轮对话后展示AI理解的结果 |
| **修正功能** | 业务专家可以直接修改AI生成的内容 |
| **自动验证** | Validation Gate三层验证机制确保数据质量 |
| **自修复** | 验证失败时自动生成追问，循环修复 |

## 技术选型

### 对比分析

| 维度 | LangGraph | Claude SDK | 结论 |
|------|----------|-----------|------|
| **核心价值** | 显式状态机图 | LLM工具调用 | Claude SDK更适合单Agent对话 |
| **状态管理** | 内置StateGraph | 需自己管理 | 自研状态管理更灵活 |
| **工具调用** | 内置@tool装饰器 | 原生tool_use | Claude SDK原生支持 |
| **会话持久化** | 内置checkpointer | 需自己实现 | 轻量级存储即可 |
| **代码复杂度** | 高 (~100行) | 低 (~50行) | Claude SDK更简洁 |
| **学习成本** | 高 | 低 | Claude SDK更易上手 |
| **灵活性** | 低（受框架约束） | 高 | Claude SDK更灵活 |
| **迭代速度** | 慢 | 快 | Claude SDK更适合快速迭代 |

### 选型决策

| 组件 | 选择 | 理由 |
|------|------|------|
| **LLM SDK** | Claude SDK | 工具调用能力强，中文支持好 |
| **状态存储** | SQLite/Redis | 轻量级，易于部署 |
| **Agent Loop** | 自研(~50行) | 简单可控，易于定制 |
| **验证机制** | 自研Validation Gate | 业务规则、增量更新、验证逻辑 |

---

## 架构设计

### 整体架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                       共创对话模块                                  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐          │
│  │  Agent Loop  │───→│ Validation   │───→│   Compiler   │          │
│  │  (Claude SDK)│    │    Gate      │    │    (下游)    │          │
│  │  灵活对话    │    │  严格验证    │    │              │          │
│  └──────┬───────┘    └──────┬───────┘    └──────────────┘          │
│         │                   │                                       │
│         ↓                   ↓                                       │
│  ┌──────────────┐    ┌──────────────┐                              │
│  │  Completeness│    │  自动修正    │                              │
│  │  Checklist   │    │  生成追问    │                              │
│  │  (引导对话)  │←───│  (循环修复)  │                              │
│  └──────────────┘    └──────────────┘                              │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 核心设计理念

```
Agent Loop（灵活层）：负责自然语言对话，收集业务知识
    ↓
Validation Gate（严格层）：负责验证数据质量，确保符合编译要求
    ↓
自动修正：验证失败时，自动生成追问，引导用户补充/修正
    ↓
循环往复：直到数据完全通过验证
```

---

## Agent Loop设计

### 状态定义

```python
from typing import TypedDict, Annotated, List, Optional
from anthropic.types import ToolUseBlock

class WorkflowSpec(TypedDict):
    workflow_id: str
    workflow_name: str
    description: str
    start_events: List[dict]
    end_events: List[dict]
    activities: List[dict]
    gateways: List[dict]
    connections: List[dict]

class CollectedData(TypedDict):
    basic_info: Optional[dict]
    process_structure: Optional[dict]
    events: Optional[dict]
    rules: Optional[dict]
    data_model: Optional[dict]
    roles: Optional[dict]
    tools: Optional[dict]

class ValidationError(TypedDict):
    field: str
    message: str
    severity: str  # error, warning
    type: str  # missing_field, invalid_reference, duplicate_id, type_mismatch

class CompletenessStatus(TypedDict):
    status: str  # pending, completed, partial
    confidence: float  # 0-1

class CompletenessChecklist(TypedDict):
    basic_info: dict
    process_structure: dict
    events: dict
    rules: dict
    data_model: dict
    roles: dict
    tools: dict

class DialogueState(TypedDict):
    conversation_id: str
    messages: List[dict]
    workflow_spec: WorkflowSpec
    collected_data: CollectedData
    checklist: CompletenessChecklist
    validation_errors: List[ValidationError]
    is_complete: bool
```

### Agent Loop实现

```python
import anthropic
from anthropic.types import ToolUseBlock

class CollaborativeDialogueAgent:
    """共创对话Agent"""
    
    def __init__(self, api_key: str):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.state_store = StateStore()
        self.data_updater = DataUpdater()
        self.checklist = CompletenessChecklist()
        self.error_handler = ErrorHandler()
        self.validator = ValidationGate()
    
    def chat(self, conversation_id: str, user_message: str) -> dict:
        """处理用户消息"""
        
        state = self.state_store.load(conversation_id)
        messages = state.get("messages", [])
        collected_data = state.get("collected_data", {})
        checklist = state.get("checklist", self.checklist.get_initial())
        
        while True:
            all_messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "system", "content": f"完整性清单：{self._format_checklist(checklist)}"},
                *messages,
                {"role": "user", "content": user_message}
            ]
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=4096,
                tools=self._get_tools(),
                messages=all_messages
            )
            
            tool_calls = [b for b in response.content if isinstance(b, ToolUseBlock)]
            
            if tool_calls:
                for call in tool_calls:
                    result = self._execute_tool(call)
                    
                    if call.name in ["write_field", "update_field"]:
                        collected_data = self.data_updater.update(
                            collected_data,
                            call.input.get("field_path"),
                            call.input.get("value") or call.input.get("delta"),
                            call.input.get("source", "user")
                        )
                        checklist = self.checklist.update(
                            checklist,
                            call.input.get("field_path"),
                            "completed",
                            confidence=0.8
                        )
                    
                    if call.name == "validate_all":
                        validation_result = self.validator.validate(collected_data)
                        
                        if not validation_result['valid']:
                            follow_up = self.error_handler.generate_follow_up(
                                validation_result['errors'][0]
                            )
                            user_message = follow_up
                            continue
                    
                    messages.append({"role": "assistant", "content": response.content})
                    messages.append({
                        "role": "user", 
                        "content": [{"type": "tool_result", "tool_use_id": call.id, "content": result}]
                    })
            else:
                agent_message = response.content[0].text
                
                self.state_store.save(conversation_id, {
                    "messages": messages,
                    "collected_data": collected_data,
                    "checklist": checklist
                })
                
                return {
                    "agent_message": agent_message,
                    "collected_data": collected_data,
                    "checklist": checklist,
                    "is_complete": self.checklist.is_complete(checklist),
                    "validation_result": self.validator.validate(collected_data)
                }
    
    def _get_tools(self) -> list:
        """获取工具定义"""
        return [
            {
                "name": "write_field",
                "description": "写入字段值到collected_data",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "field_path": {"type": "string", "description": "字段路径，如：basic_info.workflow_name"},
                        "value": {"type": "object", "description": "字段值"},
                        "source": {"type": "string", "description": "来源说明：用户直接描述/推断/默认值"}
                    },
                    "required": ["field_path", "value"]
                }
            },
            {
                "name": "update_field",
                "description": "增量更新字段值",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "field_path": {"type": "string", "description": "字段路径"},
                        "delta": {"type": "object", "description": "增量更新内容"},
                        "source": {"type": "string", "description": "来源说明"}
                    },
                    "required": ["field_path", "delta"]
                }
            },
            {
                "name": "validate_all",
                "description": "验证所有数据的完整性和一致性",
                "input_schema": {"type": "object", "properties": {}}
            },
            {
                "name": "generate_document",
                "description": "生成知识包文档",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "document_type": {"type": "string", "description": "文档类型：process/events/sla/rules/data_model/roles/tools/all"}
                    },
                    "required": ["document_type"]
                }
            }
        ]
    
    def _execute_tool(self, call: ToolUseBlock) -> dict:
        """执行工具"""
        tool_name = call.name
        args = call.input
        
        if tool_name == "write_field":
            return {"status": "success", "field_path": args.get("field_path")}
        elif tool_name == "update_field":
            return {"status": "success", "field_path": args.get("field_path")}
        elif tool_name == "validate_all":
            return {"status": "success"}
        elif tool_name == "generate_document":
            return {"status": "success", "document_type": args.get("document_type")}
        
        return {"status": "error", "message": f"未知工具: {tool_name}"}
    
    def _format_checklist(self, checklist: dict) -> str:
        """格式化完整性清单"""
        pending = []
        for section, fields in checklist.items():
            for field, status in fields.items():
                if status.get("status") == "pending":
                    pending.append(f"{section}.{field}")
        
        return f"待填写字段：{pending}" if pending else "所有字段已填写"
```

---

## Validation Gate设计

### 三层验证机制

```
第1层：Schema验证（Pydantic）
    ↓ 验证通过
第2层：一致性验证（跨文件引用检查）
    ↓ 验证通过
第3层：静态分析（流程可达性检查）
    ↓ 验证通过
输出结构化业务知识给编译层
```

### 第1层：Schema验证

```python
from pydantic import BaseModel, Field, ValidationError
from typing import List, Optional

class ActivityInput(BaseModel):
    name: str = Field(description="参数名")
    type: str = Field(description="数据类型")
    required: bool = True
    description: str = ""

class Activity(BaseModel):
    activity_id: str = Field(description="活动ID，格式：act_xxx")
    activity_name: str = Field(description="活动名称")
    activity_type: str = Field(description="user_task或service_task")
    actor: str = Field(description="执行者角色ID")
    description: str = ""
    inputs: List[ActivityInput] = []
    outputs: List[dict] = []

class Decision(BaseModel):
    condition: str = Field(description="条件表达式")
    target: str = Field(description="目标节点ID")
    description: str = ""

class Gateway(BaseModel):
    gateway_id: str = Field(description="网关ID")
    gateway_type: str = Field(description="exclusive或parallel")
    name: str = Field(description="网关名称")
    decisions: List[Decision] = []

class Connection(BaseModel):
    from_: str = Field(alias="from", description="源节点ID")
    to: str = Field(description="目标节点ID")
    condition: Optional[str] = None

class ProcessSpec(BaseModel):
    process_id: str = Field(description="流程ID")
    process_name: str = Field(description="流程名称")
    version: str = "1.0"
    description: str = ""
    start_events: List[dict] = []
    end_events: List[dict] = []
    activities: List[Activity] = []
    gateways: List[Gateway] = []
    connections: List[Connection] = []

def validate_schema(data: dict) -> tuple:
    """Schema验证"""
    try:
        spec = ProcessSpec(**data)
        return spec, None
    except ValidationError as e:
        errors = []
        for error in e.errors():
            errors.append({
                'field': '.'.join(str(loc) for loc in error['loc']),
                'message': error['msg'],
                'type': 'schema_error',
                'severity': 'error'
            })
        return None, errors
```

### 第2层：一致性验证

```python
def validate_consistency(data: dict) -> list:
    """一致性验证"""
    
    errors = []
    activities = data.get('activities', [])
    activity_ids = [a.get('activity_id') for a in activities if isinstance(a, dict)]
    
    # 检查活动ID唯一性
    if len(activity_ids) != len(set(activity_ids)):
        duplicates = [id for id in activity_ids if activity_ids.count(id) > 1]
        errors.append({
            'type': 'duplicate_id',
            'message': f"活动ID重复: {list(set(duplicates))}",
            'severity': 'error'
        })
    
    # 检查连接引用
    gateways = data.get('gateways', [])
    gateway_ids = [g.get('gateway_id') for g in gateways if isinstance(g, dict)]
    
    start_events = data.get('start_events', [])
    start_event_ids = [e.get('event_id') for e in start_events if isinstance(e, dict)]
    
    end_events = data.get('end_events', [])
    end_event_ids = [e.get('event_id') for e in end_events if isinstance(e, dict)]
    
    valid_ids = set(activity_ids + gateway_ids + start_event_ids + end_event_ids)
    
    for conn in data.get('connections', []):
        from_id = conn.get('from')
        to_id = conn.get('to')
        
        if from_id not in valid_ids and from_id != 'start':
            errors.append({
                'type': 'invalid_reference',
                'message': f"连接起点 '{from_id}' 不存在",
                'field': f'connections[*].from',
                'severity': 'error',
                'details': {'reference': from_id}
            })
        
        if to_id not in valid_ids:
            errors.append({
                'type': 'invalid_reference',
                'message': f"连接终点 '{to_id}' 不存在",
                'field': f'connections[*].to',
                'severity': 'error',
                'details': {'reference': to_id}
            })
    
    # 检查网关条件完备性
    for gateway in gateways:
        decisions = gateway.get('decisions', [])
        if not decisions:
            errors.append({
                'type': 'missing_field',
                'message': f"网关 '{gateway.get('gateway_id')}' 缺少决策规则",
                'field': f'gateways[*].decisions',
                'severity': 'error'
            })
        else:
            has_default = any(not d.get('condition') for d in decisions)
            if not has_default:
                errors.append({
                    'type': 'missing_field',
                    'message': f"网关 '{gateway.get('gateway_id')}' 缺少默认分支",
                    'field': f'gateways[*].decisions',
                    'severity': 'warning'
                })
    
    return errors
```

### 第3层：静态分析

> **设计说明**：原设计使用"编译预演(Dry-run)"依赖编译模块，存在循环依赖风险。改为"静态分析"，不依赖完整编译模块，只检查流程结构的正确性。

```python
def validate_static_analysis(data: dict) -> dict:
    """静态分析：检查流程结构正确性"""
    
    errors = []
    
    # 检查流程可达性
    reachable_nodes = _get_reachable_nodes(data)
    end_nodes = [e.get('event_id') for e in data.get('end_events', [])]
    
    unreachable = [n for n in end_nodes if n and n not in reachable_nodes]
    if unreachable:
        errors.append({
            'type': 'unreachable_node',
            'message': f"以下结束节点不可达: {unreachable}",
            'severity': 'error'
        })
    
    # 检查孤立节点（没有入边和出边的节点）
    all_nodes = _get_all_nodes(data)
    connections = data.get('connections', [])
    
    from_nodes = {conn.get('from') for conn in connections}
    to_nodes = {conn.get('to') for conn in connections}
    
    isolated_nodes = [n for n in all_nodes if n not in from_nodes and n not in to_nodes]
    if isolated_nodes:
        errors.append({
            'type': 'isolated_node',
            'message': f"以下节点是孤立节点（没有入边和出边）: {isolated_nodes}",
            'severity': 'warning'
        })
    
    # 检查潜在死循环
    if _has_cycle(data):
        errors.append({
            'type': 'potential_cycle',
            'message': "流程可能存在死循环，请检查连接关系",
            'severity': 'warning'
        })
    
    return {
        'valid': len(errors) == 0,
        'errors': errors
    }

def _get_reachable_nodes(data: dict) -> set:
    """获取可达节点"""
    
    visited = set()
    connections = data.get('connections', [])
    start_events = [e.get('event_id') for e in data.get('start_events', [])]
    
    def dfs(node_id):
        if node_id in visited:
            return
        visited.add(node_id)
        
        for conn in connections:
            if conn.get('from') == node_id:
                dfs(conn.get('to'))
    
    for start_id in start_events:
        if start_id:
            dfs(start_id)
    
    return visited

def _get_all_nodes(data: dict) -> set:
    """获取所有节点ID"""
    
    nodes = set()
    
    for activity in data.get('activities', []):
        nodes.add(activity.get('activity_id'))
    
    for gateway in data.get('gateways', []):
        nodes.add(gateway.get('gateway_id'))
    
    for event in data.get('start_events', []):
        nodes.add(event.get('event_id'))
    
    for event in data.get('end_events', []):
        nodes.add(event.get('event_id'))
    
    return nodes

def _has_cycle(data: dict) -> bool:
    """检测是否存在潜在循环"""
    
    connections = data.get('connections', [])
    graph = {}
    
    for conn in connections:
        from_node = conn.get('from')
        to_node = conn.get('to')
        
        if from_node not in graph:
            graph[from_node] = []
        graph[from_node].append(to_node)
    
    visited = set()
    rec_stack = set()
    
    def dfs_cycle(node):
        if node not in visited:
            visited.add(node)
            rec_stack.add(node)
            
            for neighbor in graph.get(node, []):
                if neighbor not in visited and dfs_cycle(neighbor):
                    return True
                elif neighbor in rec_stack:
                    return True
        
        if node in rec_stack:
            rec_stack.remove(node)
        return False
    
    for node in graph:
        if dfs_cycle(node):
            return True
    
    return False
```

### Validation Gate整合

```python
class ValidationGate:
    """验证网关"""
    
    def validate(self, data: dict) -> dict:
        """执行三层验证"""
        
        all_errors = []
        
        # 第1层：Schema验证
        _, schema_errors = validate_schema(data.get('process_structure', {}))
        if schema_errors:
            all_errors.extend(schema_errors)
        
        # 第2层：一致性验证
        consistency_errors = validate_consistency(data.get('process_structure', {}))
        if consistency_errors:
            all_errors.extend(consistency_errors)
        
        # 第3层：编译预演
        dry_run_result = validate_compile_dry_run(data.get('process_structure', {}))
        if not dry_run_result['valid']:
            all_errors.extend(dry_run_result['errors'])
        
        return {
            'valid': len(all_errors) == 0,
            'errors': all_errors,
            'error_count': len(all_errors),
            'error_summary': self._summarize_errors(all_errors)
        }
    
    def _summarize_errors(self, errors: list) -> dict:
        """汇总错误"""
        
        summary = {
            'missing_field': 0,
            'invalid_reference': 0,
            'duplicate_id': 0,
            'type_mismatch': 0,
            'schema_error': 0,
            'unreachable_node': 0,
            'compilation_error': 0
        }
        
        for error in errors:
            error_type = error.get('type', 'unknown')
            if error_type in summary:
                summary[error_type] += 1
        
        return summary
```

---

## Completeness Checklist设计

### 数据结构

```python
class CompletenessChecklist:
    """完整性清单"""
    
    INITIAL_CHECKLIST = {
        'basic_info': {
            'workflow_id': {'status': 'pending', 'confidence': 0},
            'workflow_name': {'status': 'pending', 'confidence': 0},
            'description': {'status': 'pending', 'confidence': 0}
        },
        'process_structure': {
            'start_events': {'status': 'pending', 'count': 0},
            'end_events': {'status': 'pending', 'count': 0},
            'activities': {'status': 'pending', 'count': 0},
            'gateways': {'status': 'pending', 'count': 0},
            'connections': {'status': 'pending', 'count': 0}
        },
        'events': {
            'timer_events': {'status': 'pending', 'count': 0},
            'signal_events': {'status': 'pending', 'count': 0}
        },
        'rules': {
            'sla_rules': {'status': 'pending', 'count': 0},
            'decision_rules': {'status': 'pending', 'count': 0}
        },
        'data_model': {
            'inputs': {'status': 'pending', 'count': 0},
            'outputs': {'status': 'pending', 'count': 0}
        },
        'roles': {
            'role_definitions': {'status': 'pending', 'count': 0},
            'actor_mappings': {'status': 'pending', 'count': 0}
        },
        'tools': {
            'tool_definitions': {'status': 'pending', 'count': 0},
            'tool_bindings': {'status': 'pending', 'count': 0}
        }
    }
    
    def get_initial(self) -> dict:
        """获取初始清单"""
        return dict(self.INITIAL_CHECKLIST)
    
    def update(self, checklist: dict, field_path: str, status: str, confidence: float = 0) -> dict:
        """更新字段状态"""
        parts = field_path.split('.')
        
        if len(parts) >= 2:
            section = parts[0]
            field = parts[1]
            
            if section in checklist and field in checklist.get(section, {}):
                if isinstance(checklist[section][field], dict):
                    checklist[section][field]['status'] = status
                    if 'confidence' in checklist[section][field]:
                        checklist[section][field]['confidence'] = confidence
                    elif 'count' in checklist[section][field]:
                        checklist[section][field]['count'] += 1
                        if checklist[section][field]['count'] > 0:
                            checklist[section][field]['status'] = 'completed'
        
        return checklist
    
    def is_complete(self, checklist: dict) -> bool:
        """检查是否完整"""
        for section in checklist.values():
            for field_status in section.values():
                if isinstance(field_status, dict):
                    if field_status.get('status') == 'pending':
                        return False
        
        return True
    
    def get_pending_fields(self, checklist: dict) -> list:
        """获取所有pending状态的字段"""
        pending = []
        
        for section, fields in checklist.items():
            for field, status in fields.items():
                if isinstance(status, dict) and status.get('status') == 'pending':
                    pending.append(f"{section}.{field}")
        
        return pending
```

---

## 自动修正机制

### 错误处理规则

```python
class ErrorHandler:
    """错误处理器"""
    
    ERROR_TEMPLATES = {
        'missing_field': {
            'prompt': "我注意到工作流中缺少'{field}'信息，请补充描述一下？",
            'example': "我注意到工作流中缺少'start_events'信息，请补充描述一下流程是如何启动的？"
        },
        'invalid_reference': {
            'prompt': "我发现'{field}'中引用的'{reference}'不存在，请确认正确的引用对象？",
            'example': "我发现'connections'中引用的'act_manager_approval'不存在，请确认正确的活动ID？"
        },
        'duplicate_id': {
            'prompt': "我发现有重复的'{id_type}'，请确认哪些需要保留？",
            'example': "我发现有重复的'activity_id'，请确认哪些需要保留？"
        },
        'type_mismatch': {
            'prompt': "'{field}'的类型应该是'{expected_type}'，但当前值是'{actual_value}'，请修正？",
            'example': "'actor'的类型应该是'角色ID'（如employee），但当前值是'员工'，请修正？"
        },
        'schema_error': {
            'prompt': "'{field}'字段存在问题：{message}，请修正？",
            'example': "'activities[0].activity_id'字段存在问题：字段为空，请提供活动ID？"
        },
        'unreachable_node': {
            'prompt': "我发现'{node}'节点不可达，请检查连接关系是否正确？",
            'example': "我发现'event_approved'节点不可达，请检查连接关系是否正确？"
        },
        'compilation_error': {
            'prompt': "编译预演时发现问题：{message}，请确认一下？",
            'example': "编译预演时发现问题：缺少开始事件，请补充？"
        }
    }
    
    def generate_follow_up(self, error: dict) -> str:
        """生成追问"""
        
        error_type = error.get('type', 'unknown')
        template = self.ERROR_TEMPLATES.get(error_type)
        
        if template:
            details = error.get('details', {})
            details['field'] = error.get('field', '')
            details['message'] = error.get('message', '')
            
            return template['prompt'].format(**details)
        
        return f"我发现一个问题：{error.get('message', '未知错误')}，请您确认一下？"
```

---

## 增量更新机制

### 实现方案

```python
class DataUpdater:
    """增量数据更新器"""
    
    def update(self, collected_data: dict, field_path: str, value: any, source: str = "user") -> dict:
        """增量更新字段"""
        
        path_parts = field_path.split('.')
        
        if len(path_parts) == 1:
            collected_data[path_parts[0]] = value
        elif len(path_parts) == 2:
            section, field = path_parts
            if section not in collected_data:
                collected_data[section] = {}
            collected_data[section][field] = value
        elif len(path_parts) == 3:
            section, field, subfield = path_parts
            if section not in collected_data:
                collected_data[section] = {}
            if field not in collected_data[section]:
                collected_data[section][field] = {}
            collected_data[section][field][subfield] = value
        
        return collected_data
    
    def update_array(self, collected_data: dict, field_path: str, item: dict) -> dict:
        """向数组中添加元素"""
        
        path_parts = field_path.split('.')
        
        if len(path_parts) == 2:
            section, field = path_parts
            if section not in collected_data:
                collected_data[section] = {}
            if field not in collected_data[section]:
                collected_data[section][field] = []
            
            existing_items = collected_data[section][field]
            
            item_id = item.get('activity_id') or item.get('gateway_id') or item.get('event_id')
            if item_id:
                for i, existing in enumerate(existing_items):
                    existing_id = existing.get('activity_id') or existing.get('gateway_id') or existing.get('event_id')
                    if existing_id == item_id:
                        existing_items[i] = item
                        return collected_data
            
            existing_items.append(item)
        
        return collected_data
```

### 图变换操作（增强版）

> **设计说明**：当用户进行结构性变更（如修改活动顺序、重排连接关系）时，需要图变换操作来处理。

```python
class GraphTransformer:
    """图变换器：处理流程结构的结构性变更"""
    
    def reorder_activities(self, collected_data: dict, activity_ids: list) -> dict:
        """重排活动顺序"""
        
        process = collected_data.get('process_structure', {})
        activities = process.get('activities', [])
        connections = process.get('connections', [])
        
        # 按照新顺序重新排列活动
        ordered_activities = []
        for id in activity_ids:
            for activity in activities:
                if activity.get('activity_id') == id:
                    ordered_activities.append(activity)
                    break
        
        # 更新活动列表
        process['activities'] = ordered_activities
        
        # 更新连接关系（重新生成顺序连接）
        new_connections = []
        
        # 删除旧的顺序连接
        for conn in connections:
            if not self._is_sequential_connection(conn, activities):
                new_connections.append(conn)
        
        # 添加新的顺序连接
        for i in range(len(ordered_activities) - 1):
            from_id = ordered_activities[i].get('activity_id')
            to_id = ordered_activities[i + 1].get('activity_id')
            
            # 检查是否已存在
            exists = any(c.get('from') == from_id and c.get('to') == to_id for c in new_connections)
            if not exists:
                new_connections.append({
                    'from': from_id,
                    'to': to_id
                })
        
        process['connections'] = new_connections
        collected_data['process_structure'] = process
        
        return collected_data
    
    def insert_activity(self, collected_data: dict, activity: dict, after_activity_id: str) -> dict:
        """在指定活动后插入新活动"""
        
        process = collected_data.get('process_structure', {})
        activities = process.get('activities', [])
        connections = process.get('connections', [])
        
        # 找到插入位置
        insert_index = None
        for i, act in enumerate(activities):
            if act.get('activity_id') == after_activity_id:
                insert_index = i + 1
                break
        
        if insert_index is None:
            insert_index = len(activities)
        
        # 插入活动
        activities.insert(insert_index, activity)
        
        # 更新连接关系
        new_connections = []
        
        # 找到after_activity_id的出边
        for conn in connections:
            if conn.get('from') == after_activity_id:
                # 原出边改为从新活动出发
                new_connections.append({
                    'from': activity.get('activity_id'),
                    'to': conn.get('to'),
                    'condition': conn.get('condition')
                })
            else:
                new_connections.append(conn)
        
        # 添加从after_activity_id到新活动的连接
        new_connections.append({
            'from': after_activity_id,
            'to': activity.get('activity_id')
        })
        
        process['connections'] = new_connections
        collected_data['process_structure'] = process
        
        return collected_data
    
    def delete_activity(self, collected_data: dict, activity_id: str) -> dict:
        """删除活动"""
        
        process = collected_data.get('process_structure', {})
        activities = process.get('activities', [])
        connections = process.get('connections', [])
        
        # 删除活动
        activities = [a for a in activities if a.get('activity_id') != activity_id]
        
        # 更新连接关系
        new_connections = []
        
        for conn in connections:
            if conn.get('from') == activity_id:
                # 如果有入边到被删除节点，重新连接
                incoming_conns = [c for c in connections if c.get('to') == activity_id]
                for incoming in incoming_conns:
                    new_connections.append({
                        'from': incoming.get('from'),
                        'to': conn.get('to'),
                        'condition': conn.get('condition')
                    })
            elif conn.get('to') == activity_id:
                # 删除指向被删除节点的连接
                pass
            else:
                new_connections.append(conn)
        
        process['activities'] = activities
        process['connections'] = new_connections
        collected_data['process_structure'] = process
        
        return collected_data
    
    def update_gateway_conditions(self, collected_data: dict, gateway_id: str, decisions: list) -> dict:
        """更新网关决策条件"""
        
        process = collected_data.get('process_structure', {})
        gateways = process.get('gateways', [])
        
        for gateway in gateways:
            if gateway.get('gateway_id') == gateway_id:
                gateway['decisions'] = decisions
                break
        
        collected_data['process_structure'] = process
        
        return collected_data
    
    def _is_sequential_connection(self, conn: dict, activities: list) -> bool:
        """判断连接是否为顺序连接"""
        
        from_id = conn.get('from')
        to_id = conn.get('to')
        
        # 检查是否都是活动节点
        is_activity = lambda id: any(a.get('activity_id') == id for a in activities)
        
        return is_activity(from_id) and is_activity(to_id) and not conn.get('condition')
```

---

## 对话策略

### 阶段策略

| 阶段 | 策略 | 示例 |
|------|------|------|
| **引导阶段** | 主动提问，逐步引导 | "您好！我来帮您创建业务工作流。请告诉我流程的名称？" |
| **采集阶段** | 根据checklist逐一确认 | "根据清单，还缺少活动定义，请描述流程中的主要步骤？" |
| **验证阶段** | 总结确认，发现遗漏 | "已收集以下信息，请确认是否完整：..." |
| **生成阶段** | 展示结果，征求意见 | "工作流已生成！请查看流程图，是否需要调整？" |

### System Prompt设计

```python
SYSTEM_PROMPT = """
你是一位资深的业务流程分析师，正在帮助业务专家创建工作流。

你的职责：
1. 通过自然语言对话，引导业务专家描述业务流程
2. 将自然语言描述转化为结构化数据，保存到collected_data中
3. 识别信息缺失，主动提问补充
4. 验证数据完整性和一致性
5. 生成完整的工作流知识包

工作流知识包包含以下部分：
- basic_info：工作流名称、描述
- process_structure：活动、网关、连接关系
- events：启动事件、定时事件、信号事件
- rules：SLA规则、决策规则
- data_model：输入输出数据结构
- roles：角色定义、权限
- tools：工具需求清单

对话策略：
- 采用引导式对话，逐步收集信息
- 允许用户跳跃描述，自动识别并分类信息
- 用户修正时，增量更新，不覆盖无关信息
- 每轮对话后展示当前理解，征求确认
- 参考完整性清单，优先询问缺失的信息
- 信息完整后自动触发验证和文档生成

可用工具：
- write_field(field_path, value, source)：写入字段
- update_field(field_path, delta, source)：增量更新字段
- validate_all()：验证完整性
- generate_document(document_type)：生成文档

请用中文回复，语气友好、专业。
"""
```

---

## 与其他模块的交互

### 数据流转

```
共创对话模块
    ↓
collected_data（结构化业务知识）
    ↓
Validation Gate验证通过
    ↓
知识包文件生成（7个YAML/JSON文件）
    ↓
编译层编译
    ↓
可执行工作流
    ↓
运行时执行
```

### API契约

#### 输入

```python
class DialogueRequest(BaseModel):
    conversation_id: str = Field(description="对话ID")
    user_message: str = Field(description="用户消息")
    context: Optional[dict] = Field(description="上下文信息")
```

#### 输出

```python
class DialogueResponse(BaseModel):
    conversation_id: str = Field(description="对话ID")
    agent_message: str = Field(description="Agent回复")
    collected_data: dict = Field(description="当前收集的数据")
    checklist: dict = Field(description="完整性清单")
    is_complete: bool = Field(description="是否收集完成")
    validation_result: dict = Field(description="验证结果")
    confidence_scores: dict = Field(description="置信度评分")
```

#### 输出给编译层

```python
class KnowledgeKitOutput(BaseModel):
    workflow_id: str
    workflow_name: str
    process: dict
    events: dict
    sla_rules: dict
    data_schema: dict
    roles: dict
    tools: dict
    knowledge: str
    validation_result: dict
    completeness_score: float
    confidence_scores: dict
```

---

## 端到端测试验证

### 测试场景

```python
def test_end_to_end():
    """端到端测试"""
    
    agent = CollaborativeDialogueAgent(api_key="test_key")
    conversation_id = "test_expense_approval"
    
    # 第1轮：用户描述流程
    result1 = agent.chat(conversation_id, "我需要一个报销审批流程")
    assert "请告诉我流程的名称" in result1['agent_message']
    
    # 第2轮：用户补充基本信息
    result2 = agent.chat(conversation_id, "流程名称：报销审批流程，员工提交后主管审批")
    assert result2['collected_data'].get('basic_info', {}).get('workflow_name') == "报销审批流程"
    
    # 第3轮：用户补充金额规则
    result3 = agent.chat(conversation_id, "金额超过1000需要经理审批")
    assert len(result3['collected_data'].get('process_structure', {}).get('gateways', [])) > 0
    
    # 最终验证
    final_result = agent.chat(conversation_id, "完成")
    
    assert final_result['is_complete'] == True
    assert final_result['validation_result']['valid'] == True
```

---

## 核心技术栈

| 技术 | 用途 |
|------|------|
| Claude SDK | LLM调用、工具调用 |
| Pydantic | Schema验证 |
| SQLite/Redis | 状态持久化 |
| FastAPI | API接口 |

---

## 关键设计决策

### 为什么选择Claude SDK而非LangGraph？

1. **共创对话是线性Agent Loop，不需要图结构**
2. **Claude SDK更简洁（~50行 vs ~100行）**
3. **学习成本更低**
4. **更灵活，不受框架约束**

### 为什么需要Validation Gate？

1. **LLM输出非确定性，需要严格验证**
2. **编译层需要确定性输入**
3. **自动修正机制确保数据质量**

### 为什么需要Completeness Checklist？

1. **引导对话方向，避免盲目追问**
2. **让LLM始终知道哪些信息缺失**
3. **提供完整性量化指标**

---

## 总结

共创对话模块采用**Claude SDK + 极简Agent Loop + Validation Gate**架构：

1. **Agent Loop**：负责自然语言对话，收集业务知识
2. **Validation Gate**：三层验证机制确保数据质量
3. **Completeness Checklist**：引导对话方向
4. **自动修正机制**：验证失败时自动生成追问

这套架构既保持了对话的灵活性，又确保了输出的稳定性，能够生成符合编译层要求的结构化业务知识。