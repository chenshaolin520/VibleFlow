# M2 - 知识包生成模块

## 概述

知识包生成模块是VibeFlow的**核心竞争力模块**，负责将对话收集的业务信息转化为结构化文件，形成完整的工作流知识包。知识包采用**3文件MVP + 4文件扩展**的版本策略，兼顾快速交付和功能完整性。

## 核心能力

| 能力 | 描述 |
|------|------|
| **模板引擎** | 根据模板生成结构化文件 |
| **Schema验证** | 确保文件格式符合规范 |
| **一致性检查** | 检查文件间的引用一致性 |
| **版本管理** | 支持知识包版本控制 |
| **增量更新** | 支持部分更新，无需重新生成全部文件 |

## 文件生成映射

### MVP版本（3文件）

| 采集阶段 | 生成文件 | 内容来源 | 必要性 |
|---------|---------|---------|--------|
| collect_basic_info | process.yaml | 工作流名称、描述 | 必须 |
| collect_process | process.yaml | 活动、网关、连接关系 | 必须 |
| collect_roles | roles.yaml | 角色定义与权限 | 必须 |
| collect_tools | tools.yaml | 工具清单与绑定 | 必须 |

> **目标**：业务专家半天内完成MVP版本，即可编译运行完整的工作流

### v2扩展（4文件）

| 采集阶段 | 生成文件 | 内容来源 | 必要性 |
|---------|---------|---------|--------|
| collect_events | events.yaml | 启动事件、定时事件、消息事件 | 可选 |
| collect_rules | sla-rules.yaml | SLA规则、超时策略 | 可选 |
| collect_data_model | data-schema.json | 输入输出数据结构 | 可选 |
| (自动生成) | knowledge.md | 业务知识与政策说明 | 可选 |

> **目标**：在MVP基础上逐步完善，提升工作流的完整性和自动化程度

## 生成流程

```
collected_data (内存中间表示)
    ↓
模板引擎 (Jinja2)
    ↓
文件序列化 (YAML/JSON/Markdown)
    ↓
Schema验证 (Pydantic)
    ↓
一致性检查 (引用检查)
    ↓
输出知识包到workflow-kit目录
    ├── MVP版本：3个文件 (process.yaml + roles.yaml + tools.yaml)
    └── v2扩展：4个文件 (events.yaml + sla-rules.yaml + data-schema.json + knowledge.md)
```

## 模板引擎设计

### 模板结构

```
templates/
├── process.yaml.jinja2        # process.yaml模板
├── events.yaml.jinja2         # events.yaml模板
├── sla-rules.yaml.jinja2      # sla-rules.yaml模板
├── data-schema.json.jinja2    # data-schema.json模板
├── roles.yaml.jinja2          # roles.yaml模板
├── tools.yaml.jinja2          # tools.yaml模板
└── knowledge.md.jinja2        # knowledge.md模板
```

### process.yaml模板示例

```jinja2
process:
  process_id: "{{ workflow_id }}"
  process_name: "{{ workflow_name }}"
  version: "1.0"
  description: "{{ description }}"
  
  start_events:
    {% for event in start_events %}
    - event_id: "{{ event.event_id }}"
      event_type: "{{ event.event_type }}"
      trigger: "{{ event.trigger }}"
      {% if event.required_inputs %}
      required_inputs:
        {% for input in event.required_inputs %}
        - "{{ input }}"
        {% endfor %}
      {% endif %}
    {% endfor %}
  
  end_events:
    {% for event in end_events %}
    - event_id: "{{ event.event_id }}"
      event_type: "{{ event.event_type }}"
      description: "{{ event.description }}"
    {% endfor %}
  
  activities:
    {% for activity in activities %}
    - activity_id: "{{ activity.activity_id }}"
      activity_name: "{{ activity.activity_name }}"
      activity_type: "{{ activity.activity_type }}"
      actor: "{{ activity.actor }}"
      description: "{{ activity.description }}"
      
      inputs:
        {% for input in activity.inputs %}
        {{ input.name }}:
          type: "{{ input.type }}"
          required: {{ input.required }}
          description: "{{ input.description }}"
        {% endfor %}
      
      outputs:
        {% for output in activity.outputs %}
        {{ output.name }}:
          type: "{{ output.type }}"
          description: "{{ output.description }}"
        {% endfor %}
      
      {% if activity.next %}
      next: "{{ activity.next }}"
      {% endif %}
    {% endfor %}
  
  gateways:
    {% for gateway in gateways %}
    - gateway_id: "{{ gateway.gateway_id }}"
      gateway_type: "{{ gateway.gateway_type }}"
      name: "{{ gateway.name }}"
      
      decisions:
        {% for decision in gateway.decisions %}
        - condition: "{{ decision.condition }}"
          target: "{{ decision.target }}"
          description: "{{ decision.description }}"
        {% endfor %}
    {% endfor %}
  
  connections:
    {% for conn in connections %}
    - from: "{{ conn.from }}"
      to: "{{ conn.to }}"
      {% if conn.condition %}
      condition: "{{ conn.condition }}"
      {% endif %}
    {% endfor %}
```

## Schema验证

### Pydantic模型定义

```python
from pydantic import BaseModel, Field
from typing import List, Optional

class StartEvent(BaseModel):
    event_id: str
    event_type: str
    trigger: str
    required_inputs: Optional[List[str]] = None

class EndEvent(BaseModel):
    event_id: str
    event_type: str
    description: str

class ActivityInput(BaseModel):
    name: str
    type: str
    required: bool = True
    description: str = ""

class ActivityOutput(BaseModel):
    name: str
    type: str
    description: str = ""

class Activity(BaseModel):
    activity_id: str
    activity_name: str
    activity_type: str = Field(description="user_task或service_task")
    actor: str
    description: str
    inputs: List[ActivityInput]
    outputs: List[ActivityOutput]
    next: Optional[str] = None

class Decision(BaseModel):
    condition: str
    target: str
    description: str

class Gateway(BaseModel):
    gateway_id: str
    gateway_type: str = Field(description="exclusive或parallel")
    name: str
    decisions: List[Decision]

class Connection(BaseModel):
    from_: str = Field(alias="from")
    to: str
    condition: Optional[str] = None

class ProcessSpec(BaseModel):
    process_id: str
    process_name: str
    version: str = "1.0"
    description: str
    start_events: List[StartEvent]
    end_events: List[EndEvent]
    activities: List[Activity]
    gateways: List[Gateway]
    connections: List[Connection]
```

### 验证执行

```python
from pydantic import ValidationError

def validate_process_spec(data: dict) -> tuple:
    """验证process.yaml数据"""
    try:
        spec = ProcessSpec(**data)
        return spec, None
    except ValidationError as e:
        errors = []
        for error in e.errors():
            errors.append({
                'field': '.'.join(error['loc']),
                'message': error['msg'],
                'type': error['type']
            })
        return None, errors
```

## 一致性检查

### 检查规则

| 规则 | 描述 | 示例 |
|------|------|------|
| **活动引用检查** | 连接中的活动ID必须存在 | conn.from必须是有效的activity_id |
| **网关引用检查** | 连接中的网关ID必须存在 | conn.to必须是有效的gateway_id |
| **输入输出匹配** | 活动的output必须在后续活动中作为input | act_submit.output必须被后续活动使用 |
| **事件引用检查** | 连接中的事件ID必须存在 | conn.from必须是有效的event_id |

### 一致性检查实现

```python
def check_consistency(process_spec: ProcessSpec) -> list:
    """检查process.yaml的一致性"""
    
    errors = []
    activity_ids = {a.activity_id for a in process_spec.activities}
    gateway_ids = {g.gateway_id for g in process_spec.gateways}
    start_event_ids = {e.event_id for e in process_spec.start_events}
    end_event_ids = {e.event_id for e in process_spec.end_events}
    
    # 检查连接的from
    for conn in process_spec.connections:
        from_id = conn.from_
        
        if from_id not in activity_ids and \
           from_id not in gateway_ids and \
           from_id not in start_event_ids:
            errors.append({
                'field': f'connections[*].from',
                'message': f"连接起点 '{from_id}' 不存在",
                'severity': 'error'
            })
        
        # 检查连接的to
        to_id = conn.to
        if to_id not in activity_ids and \
           to_id not in gateway_ids and \
           to_id not in end_event_ids:
            errors.append({
                'field': f'connections[*].to',
                'message': f"连接终点 '{to_id}' 不存在",
                'severity': 'error'
            })
    
    return errors
```

## 增量更新

### 更新策略

| 更新类型 | 处理方式 |
|---------|---------|
| **基本信息更新** | 只更新process.yaml的基本信息部分 |
| **活动更新** | 更新process.yaml的activities部分，并检查连接关系 |
| **网关更新** | 更新process.yaml的gateways部分，并检查条件表达式 |
| **工具更新** | 更新tools.yaml，并检查工具绑定 |
| **全量更新** | 重新生成所有文件（MVP + 已启用的扩展） |

### 增量更新实现

```python
def update_activity(process_spec: ProcessSpec, activity_id: str, updates: dict) -> ProcessSpec:
    """增量更新活动"""
    
    for i, activity in enumerate(process_spec.activities):
        if activity.activity_id == activity_id:
            # 更新活动属性
            for key, value in updates.items():
                if hasattr(activity, key):
                    setattr(activity, key, value)
            break
    
    return process_spec
```

## 版本管理

### 版本号规则

```
主版本号.次版本号.修订号
示例：1.0.0

- 主版本号：重大变更，不兼容之前的版本
- 次版本号：新增功能，向后兼容
- 修订号：修复bug，向后兼容
```

### 变更日志

```yaml
# CHANGELOG.yaml
version: "1.0.1"
changelog:
  - version: "1.0.1"
    date: "2026-06-30"
    changes:
      - type: "fix"
        description: "修复审批金额判断逻辑"
        affected_files:
          - "process.yaml"
      - type: "add"
        description: "新增超时升级规则"
        affected_files:
          - "sla-rules.yaml"
```

## Mock Tool机制

### 自动生成模拟工具

```python
def create_mock_tool(tool_spec: dict) -> callable:
    """为pending状态的工具创建模拟实现"""
    
    def mock_tool(**kwargs):
        outputs = {}
        for output in tool_spec.get('business_outputs', []):
            output_name = output['name']
            output_type = output.get('type', 'string')
            
            if output_type == 'string':
                outputs[output_name] = f"[模拟数据] {output_name}"
            elif output_type == 'number':
                outputs[output_name] = 0
            elif output_type == 'boolean':
                outputs[output_name] = True
            elif output_type == 'enum':
                values = output.get('values', [])
                outputs[output_name] = values[0] if values else 'default'
        
        return outputs
    
    return mock_tool

def inject_mock_tools(tools_spec: list) -> list:
    """为pending状态的工具注入模拟实现"""
    
    processed_tools = []
    for tool in tools_spec:
        if tool.get('development_status') == 'pending':
            tool['implementation'] = create_mock_tool(tool)
            tool['mock'] = True
        
        processed_tools.append(tool)
    
    return processed_tools
```

## 与其他模块的交互

| 模块 | 交互方式 | 数据传递 |
|------|---------|---------|
| 共创对话模块 | 接收collected_data | collected_data → 7个文件 |
| 可视化微调模块 | 提供process.yaml | process.yaml → 流程图渲染 |
| 工具清单管理模块 | 提供tools.yaml | tools.yaml → 状态追踪 |
| 编译模块 | 提供完整知识包 | 7个文件 → 可执行工作流 |

## 核心技术栈

| 技术 | 用途 |
|------|------|
| Jinja2 | 模板引擎 |
| PyYAML | YAML序列化 |
| Pydantic | Schema验证 |
| Git | 版本控制 |

## 总结

知识包生成模块通过模板引擎和Schema验证，将对话收集的业务信息转化为结构化文件，形成完整的工作流知识包。采用**3文件MVP + 4文件扩展**的版本策略：

- **MVP版本**：process.yaml + roles.yaml + tools.yaml，业务专家半天内完成，即可编译运行完整的工作流
- **v2扩展**：events.yaml + sla-rules.yaml + data-schema.json + knowledge.md，逐步完善功能

这些文件是业务知识的结构化沉淀，便于复用和维护。同时，Mock Tool机制确保工作流可以在工具未实现的情况下先跑起来。