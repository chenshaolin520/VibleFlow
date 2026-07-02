# M5 - 编译模块

## 概述

编译模块是VibeFlow的**核心支撑模块**，负责将工作流知识包编译为可执行的工作流。它定义了清晰的映射规则，将知识包中的结构化元素转换为运行时可执行的组件。编译模块是连接业务知识和运行时的关键桥梁，其复杂度较高，需要精心设计。

## 核心能力

| 能力 | 描述 |
|------|------|
| **节点映射** | 将YAML活动转换为运行时节点 |
| **边条件生成** | 将YAML连接转换为条件边 |
| **State定义** | 生成工作流状态定义 |
| **工具注入** | 将工具绑定注入到服务任务节点 |
| **编译验证** | 验证编译后的工作流完整性 |

## 编译流程

```
知识包文件 (MVP: 3个文件 + v2扩展: 4个文件)
    ↓
解析阶段 (YAML/JSON解析)
    ↓
映射阶段 (元素→运行时组件)
    │   ├─ start_event → StartNode
    │   ├─ end_event → EndNode  
    │   ├─ activity (user_task) → UserTaskNode
    │   ├─ activity (service_task) → ServiceTaskNode
    │   ├─ gateway (exclusive) → ConditionalEdge
    │   ├─ gateway (parallel) → ParallelEdge
    │   └─ connection → DirectEdge
    ↓
工具绑定阶段 (服务任务节点注入工具)
    │   ├─ 查找tool_bindings
    │   ├─ 获取工具实现
    │   └─ 未实现则注入Mock工具
    ↓
State生成阶段 (生成工作流状态定义)
    │   ├─ 收集所有输入输出字段
    │   ├─ 生成TypedDict State类
    │   └─ 添加流程级别字段
    ↓
图构建阶段 (构建运行时图)
    ↓
验证阶段 (检查完整性)
    │   ├─ 节点存在性检查
    │   ├─ 边引用检查
    │   ├─ 入口/出口节点检查
    │   └─ 流程可达性检查
    ↓
输出 (可执行工作流)
```

## 编译映射规则

### process.yaml元素到运行时的映射

| YAML元素 | 运行时组件 | 映射规则 | 关键操作 |
|---------|-----------|---------|---------|
| start_event | 流程入口节点 | 创建StartNode，设置初始状态 | 初始化business_data |
| end_event | 流程结束节点 | 创建EndNode，保存最终状态 | 记录流程完成日志 |
| activity (user_task) | 用户任务节点 | 创建UserTaskNode，注册到待办系统 | 创建待办任务、发送通知 |
| activity (service_task) | 服务任务节点 | 创建ServiceTaskNode，注入工具调用 | 绑定工具实现、处理输入输出映射 |
| gateway (exclusive) | 条件分支边 | 创建ConditionalEdge，条件表达式映射 | 解析条件表达式、生成评估函数 |
| gateway (parallel) | 并行分支边 | 创建ParallelEdge，同时触发多个路径 | 管理并行执行、同步等待 |
| connection | 无条件边 | 创建DirectEdge，直接跳转 | 建立节点连接关系 |

### roles.yaml元素到运行时的映射

| YAML元素 | 运行时组件 | 映射规则 |
|---------|-----------|---------|
| role_definitions | 权限规则 | 生成PermissionRule，在规则引擎中注册 |
| actor_mappings | 角色映射 | 生成ActorMapping，用于运行时角色解析 |

### tools.yaml元素到运行时的映射

| YAML元素 | 运行时组件 | 映射规则 |
|---------|-----------|---------|
| tools | 工具定义 | 生成ToolDefinition，用于工具发现和注册 |
| workflow_tool_bindings | 工具绑定 | 生成ToolBinding，注入到ServiceTaskNode |

### 映射规则详解

#### 用户任务节点映射

```python
def map_user_task(activity: dict) -> UserTaskNode:
    """将user_task映射为UserTaskNode"""
    
    node = UserTaskNode(
        node_id=activity['activity_id'],
        node_name=activity.get('activity_name', ''),
        actor=activity.get('actor', ''),
        description=activity.get('description', '')
    )
    
    # 注册到待办系统
    node.register_to_pending_system(
        actor=activity.get('actor', ''),
        task_template=f"{activity.get('activity_name', '')}",
        inputs=activity.get('inputs', [])
    )
    
    return node
```

#### 服务任务节点映射

```python
def map_service_task(activity: dict, tool_bindings: list) -> ServiceTaskNode:
    """将service_task映射为ServiceTaskNode"""
    
    # 查找工具绑定
    binding = None
    for b in tool_bindings:
        if b['task_id'] == activity['activity_id']:
            binding = b
            break
    
    # 获取工具实现
    tool = None
    if binding:
        tool_id = binding['tool_id']
        tool = _get_tool_implementation(tool_id)
    
    # 如果工具未实现，使用Mock工具
    if not tool:
        tool = _create_mock_tool(activity)
    
    node = ServiceTaskNode(
        node_id=activity['activity_id'],
        node_name=activity.get('activity_name', ''),
        tool=tool,
        input_mapping=binding.get('input_mapping', {}) if binding else {},
        output_mapping=binding.get('output_mapping', {}) if binding else {}
    )
    
    return node
```

#### 排他网关映射

```python
def map_exclusive_gateway(gateway: dict) -> list:
    """将exclusive gateway映射为条件边"""
    
    edges = []
    
    for decision in gateway.get('decisions', []):
        edge = ConditionalEdge(
            edge_id=f"edge_{gateway['gateway_id']}_{decision['target']}",
            from_node=gateway['gateway_id'],
            to_node=decision['target'],
            condition=decision['condition'],
            description=decision.get('description', '')
        )
        edges.append(edge)
    
    return edges
```

## State定义生成

### 工作流状态定义

```python
from typing import TypedDict, Annotated, List, Optional

def generate_state_definition(process_data: dict, data_schema: dict = None) -> type:
    """生成工作流状态定义"""
    
    # 收集所有输入输出字段及其类型
    field_types = {}
    
    # 从process.yaml收集
    for activity in process_data.get('activities', []):
        for inp in activity.get('inputs', []):
            field_name = inp.get('name', '')
            field_type = inp.get('type', 'string')
            field_types[field_name] = field_type
        
        for out in activity.get('outputs', []):
            field_name = out.get('name', '')
            field_type = out.get('type', 'string')
            field_types[field_name] = field_type
    
    # 从data-schema.json补充（如果存在）
    if data_schema:
        for field_name, field_spec in data_schema.get('inputs', {}).items():
            if field_name not in field_types:
                field_types[field_name] = field_spec.get('type', 'string')
        
        for field_name, field_spec in data_schema.get('outputs', {}).items():
            if field_name not in field_types:
                field_types[field_name] = field_spec.get('type', 'string')
    
    # Python类型映射
    python_types = {
        'string': str,
        'number': float,
        'integer': int,
        'boolean': bool,
        'array': List,
        'object': dict,
        'date': str,
        'datetime': str
    }
    
    # 生成State定义
    class WorkflowState(TypedDict):
        # 流程级别字段
        workflow_id: str
        process_instance_id: str
        current_node: str
        status: str
        created_at: str
        started_at: Optional[str]
        completed_at: Optional[str]
        path_history: List[dict]
        
        # 业务数据字段（动态生成）
        business_data: dict
    
    return WorkflowState
```

## 编译实现

### 完整编译流程

```python
class WorkflowCompiler:
    """工作流编译器"""
    
    def __init__(self):
        self.nodes = {}
        self.edges = []
        self.state_definition = None
    
    def compile(self, knowledge_kit: dict) -> ExecutableWorkflow:
        """编译知识包为可执行工作流"""
        
        process_data = knowledge_kit.get('process', {})
        tools_data = knowledge_kit.get('tools', {})
        tool_bindings = tools_data.get('workflow_tool_bindings', [])
        
        # 1. 生成State定义
        self.state_definition = generate_state_definition(process_data)
        
        # 2. 映射开始事件
        for event in process_data.get('start_events', []):
            node = self._map_start_event(event)
            self.nodes[event['event_id']] = node
        
        # 3. 映射活动
        for activity in process_data.get('activities', []):
            if activity.get('activity_type') == 'user_task':
                node = map_user_task(activity)
            else:
                node = map_service_task(activity, tool_bindings)
            
            self.nodes[activity['activity_id']] = node
        
        # 4. 映射网关
        for gateway in process_data.get('gateways', []):
            if gateway.get('gateway_type') == 'exclusive':
                edges = map_exclusive_gateway(gateway)
            else:
                edges = map_parallel_gateway(gateway)
            
            self.edges.extend(edges)
        
        # 5. 映射结束事件
        for event in process_data.get('end_events', []):
            node = self._map_end_event(event)
            self.nodes[event['event_id']] = node
        
        # 6. 映射无条件连接
        for conn in process_data.get('connections', []):
            if not conn.get('condition'):
                edge = DirectEdge(
                    edge_id=f"edge_{conn['from']}_{conn['to']}",
                    from_node=conn['from'],
                    to_node=conn['to']
                )
                self.edges.append(edge)
        
        # 7. 验证编译结果
        errors = self._validate_compilation()
        if errors:
            raise CompilationError(f"编译验证失败: {errors}")
        
        # 8. 生成可执行工作流
        return ExecutableWorkflow(
            workflow_id=process_data.get('process_id', ''),
            workflow_name=process_data.get('process_name', ''),
            nodes=self.nodes,
            edges=self.edges,
            state_definition=self.state_definition
        )
    
    def _validate_compilation(self) -> list:
        """验证编译结果"""
        
        errors = []
        node_ids = set(self.nodes.keys())
        
        # 检查所有边的from和to是否存在
        for edge in self.edges:
            if edge.from_node not in node_ids:
                errors.append(f"边 {edge.edge_id} 的起点 {edge.from_node} 不存在")
            
            if edge.to_node not in node_ids:
                errors.append(f"边 {edge.edge_id} 的终点 {edge.to_node} 不存在")
        
        # 检查是否有入口节点
        if not any(isinstance(node, StartNode) for node in self.nodes.values()):
            errors.append("缺少开始事件节点")
        
        # 检查是否有出口节点
        if not any(isinstance(node, EndNode) for node in self.nodes.values()):
            errors.append("缺少结束事件节点")
        
        return errors
```

## Mock工具注入

### 自动注入模拟工具

```python
def _create_mock_tool(activity: dict) -> callable:
    """为未绑定工具的service_task创建Mock工具"""
    
    def mock_tool(**kwargs):
        outputs = {}
        
        for out in activity.get('outputs', []):
            output_name = out.get('name', '')
            output_type = out.get('type', 'string')
            
            if output_type == 'string':
                outputs[output_name] = f"[Mock] {output_name}"
            elif output_type == 'number':
                outputs[output_name] = 0
            elif output_type == 'boolean':
                outputs[output_name] = True
        
        return outputs
    
    return mock_tool
```

## 编译产物

### ExecutableWorkflow结构

```python
class ExecutableWorkflow:
    """可执行工作流"""
    
    def __init__(self, workflow_id: str, workflow_name: str, 
                 nodes: dict, edges: list, state_definition: type):
        self.workflow_id = workflow_id
        self.workflow_name = workflow_name
        self.nodes = nodes
        self.edges = edges
        self.state_definition = state_definition
        self.graph = self._build_graph()
    
    def _build_graph(self) -> Graph:
        """构建运行时图"""
        
        graph = Graph()
        
        # 添加节点
        for node_id, node in self.nodes.items():
            graph.add_node(node_id, node)
        
        # 添加边
        for edge in self.edges:
            graph.add_edge(edge.from_node, edge.to_node, edge)
        
        return graph
    
    def create_instance(self, initial_state: dict) -> WorkflowInstance:
        """创建工作流实例"""
        
        return WorkflowInstance(
            workflow=self,
            initial_state=initial_state
        )
```

## 与其他模块的交互

| 模块 | 交互方式 | 数据传递 |
|------|---------|---------|
| 知识包生成模块 | 接收完整知识包 | 7个文件 → 编译 |
| 工具清单管理模块 | 获取工具实现 | tools.yaml → 工具注入 |
| 运行时模块 | 输出可执行工作流 | ExecutableWorkflow → 运行 |

## 核心技术栈

| 技术 | 用途 |
|------|------|
| LangGraph | 图构建 |
| Pydantic | 数据验证 |
| AST | 代码生成（可选） |

## 总结

编译模块是连接业务知识和运行时的关键桥梁，负责将知识包中的结构化元素转换为运行时可执行的组件。其核心职责包括：

1. **节点映射**：将process.yaml中的活动、事件、网关映射为运行时节点
2. **边生成**：将连接关系转换为条件边或无条件边
3. **工具绑定**：将tools.yaml中的工具绑定注入到服务任务节点
4. **State生成**：根据流程输入输出字段生成工作流状态定义
5. **图构建**：使用LangGraph构建运行时执行图
6. **编译验证**：验证编译结果的完整性和正确性

编译模块的复杂度较高，是整个系统的技术核心之一。它确保业务专家创建的知识包能够被正确编译为可执行的工作流。