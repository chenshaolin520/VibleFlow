# M4 - 可视化微调模块

## 概述

可视化微调模块是VibeFlow的**支撑模块**，负责流程图渲染与属性编辑。它不是主创作界面，而是作为微调工具——AI生成工作流后，业务专家可以通过可视化界面进行少量调整。

## 核心能力

| 能力 | 描述 |
|------|------|
| **流程图渲染** | 将process.yaml渲染为可视化流程图 |
| **属性编辑** | 点击节点弹出属性编辑面板 |
| **规则管理** | 表格视图管理决策规则和SLA规则 |
| **实时预览** | 修改后立即刷新流程图 |
| **导出功能** | 导出流程图为图片或SVG |

## 渲染规则

### YAML元素到图形的映射

| YAML元素 | 图形表示 | 颜色 | 交互 |
|---------|---------|------|------|
| start_event | 圆形 | 绿色 | 点击查看属性 |
| end_event | 圆形（空心） | 红色 | 点击查看属性 |
| activity (user_task) | 圆角矩形 | 蓝色 | 点击编辑属性 |
| activity (service_task) | 圆角矩形（带齿轮图标） | 橙色 | 点击编辑属性 |
| gateway (exclusive) | 菱形 | 紫色 | 点击编辑条件规则 |
| gateway (parallel) | 菱形（带+号） | 青色 | 点击编辑并行路径 |
| connection | 有向箭头 | 灰色 | 点击查看连接信息 |

### 流程图渲染实现

```python
import json

def render_process(process_data: dict) -> dict:
    """将process.yaml数据渲染为流程图数据"""
    
    nodes = []
    edges = []
    
    # 渲染开始事件
    for event in process_data.get('start_events', []):
        nodes.append({
            'id': event['event_id'],
            'type': 'start_event',
            'label': event.get('trigger', '开始'),
            'x': 100,
            'y': 200
        })
    
    # 渲染结束事件
    for event in process_data.get('end_events', []):
        nodes.append({
            'id': event['event_id'],
            'type': 'end_event',
            'label': event.get('description', '结束'),
            'x': 700,
            'y': 200
        })
    
    # 渲染活动
    for activity in process_data.get('activities', []):
        node_type = 'user_task' if activity.get('activity_type') == 'user_task' else 'service_task'
        
        nodes.append({
            'id': activity['activity_id'],
            'type': node_type,
            'label': activity.get('activity_name', ''),
            'actor': activity.get('actor', ''),
            'description': activity.get('description', ''),
            'x': 300,
            'y': 200
        })
    
    # 渲染网关
    for gateway in process_data.get('gateways', []):
        nodes.append({
            'id': gateway['gateway_id'],
            'type': gateway.get('gateway_type', 'exclusive'),
            'label': gateway.get('name', ''),
            'x': 500,
            'y': 200
        })
    
    # 渲染连接
    for conn in process_data.get('connections', []):
        edges.append({
            'id': f"edge_{conn['from']}_{conn['to']}",
            'from': conn['from'],
            'to': conn['to'],
            'condition': conn.get('condition', '')
        })
    
    return {
        'nodes': nodes,
        'edges': edges
    }
```

## 属性编辑面板

### 活动属性编辑

```python
class ActivityEditor:
    """活动属性编辑器"""
    
    def get_editor_config(self, activity_type: str) -> dict:
        """获取活动类型对应的编辑配置"""
        
        configs = {
            'user_task': {
                'fields': [
                    {'name': 'activity_name', 'type': 'text', 'label': '活动名称'},
                    {'name': 'actor', 'type': 'select', 'label': '执行者'},
                    {'name': 'description', 'type': 'textarea', 'label': '描述'},
                    {'name': 'inputs', 'type': 'table', 'label': '输入参数'},
                    {'name': 'outputs', 'type': 'table', 'label': '输出参数'},
                    {'name': 'sla_duration', 'type': 'duration', 'label': '最长处理时间'}
                ]
            },
            'service_task': {
                'fields': [
                    {'name': 'activity_name', 'type': 'text', 'label': '活动名称'},
                    {'name': 'description', 'type': 'textarea', 'label': '描述'},
                    {'name': 'tool_binding', 'type': 'select', 'label': '工具绑定'},
                    {'name': 'retry_policy', 'type': 'object', 'label': '重试策略'}
                ]
            }
        }
        
        return configs.get(activity_type, {})
    
    def update_activity(self, activity_id: str, updates: dict) -> None:
        """更新活动属性"""
        activity = self._get_activity(activity_id)
        
        for key, value in updates.items():
            if key in activity:
                activity[key] = value
```

### 属性编辑面板UI结构

```
┌──────────────────────────────────────────────────────┐
│           属性编辑面板（act_manager_approval）        │
├──────────────────────────────────────────────────────┤
│                                                      │
│  📝 基本信息                                         │
│  ├─ 活动名称：[主管审批 ________________]             │
│  ├─ 执行者：  [direct_manager ▼]                    │
│  └─ 描述：    [直接主管审批（≤1000元） ________]     │
│                                                      │
│  📥 输入参数                                         │
│  ┌──────────────┬──────────┬──────────────────────┐  │
│  │ 参数名       │ 类型     │ 描述                 │  │
│  ├──────────────┼──────────┼──────────────────────┤  │
│  │ application_id│ string  │ 申请ID               │  │
│  │ amount       │ number  │ 报销金额             │  │
│  └──────────────┴──────────┴──────────────────────┘  │
│  [+ 添加参数]                                         │
│                                                      │
│  📤 输出参数                                         │
│  ┌──────────────┬──────────┬──────────────────────┐  │
│  │ 参数名       │ 类型     │ 描述                 │  │
│  ├──────────────┼──────────┼──────────────────────┤  │
│  │ approval_result│ enum   │ 审批结果             │  │
│  │ approval_comment│ string│ 审批意见             │  │
│  └──────────────┴──────────┴──────────────────────┘  │
│                                                      │
│  ⏱️ SLA设置                                          │
│  ├─ 最长处理时间：[3 天 ▼]                           │
│  ├─ 排除周末：[✓]                                   │
│  └─ 超时升级：[升级上级 ▼]                           │
│                                                      │
│  [✓ 保存]  [✗ 取消]                                  │
│                                                      │
└──────────────────────────────────────────────────────┘
```

## 规则管理表格

### 决策规则表

```python
class DecisionTableManager:
    """决策规则表管理器"""
    
    def get_table_data(self, gateway_id: str) -> list:
        """获取网关的决策规则表格数据"""
        
        gateway = self._get_gateway(gateway_id)
        rows = []
        
        for i, decision in enumerate(gateway.get('decisions', [])):
            rows.append({
                'id': i,
                'condition': decision.get('condition', ''),
                'target': decision.get('target', ''),
                'description': decision.get('description', '')
            })
        
        return rows
    
    def add_rule(self, gateway_id: str, condition: str, 
                target: str, description: str) -> None:
        """添加决策规则"""
        
        gateway = self._get_gateway(gateway_id)
        
        if 'decisions' not in gateway:
            gateway['decisions'] = []
        
        gateway['decisions'].append({
            'condition': condition,
            'target': target,
            'description': description
        })
    
    def update_rule(self, gateway_id: str, rule_index: int, updates: dict) -> None:
        """更新决策规则"""
        
        gateway = self._get_gateway(gateway_id)
        decision = gateway.get('decisions', [])[rule_index]
        
        for key, value in updates.items():
            if key in decision:
                decision[key] = value
```

### SLA规则表

```python
class SLATableManager:
    """SLA规则表管理器"""
    
    def get_table_data(self) -> list:
        """获取SLA规则表格数据"""
        
        rows = []
        for activity in self.process_data.get('activities', []):
            sla = activity.get('sla', {})
            rows.append({
                'activity_id': activity['activity_id'],
                'activity_name': activity.get('activity_name', ''),
                'max_duration': sla.get('max_duration', ''),
                'exclude_weekends': sla.get('exclude_weekends', False),
                'escalation': sla.get('escalation', '')
            })
        
        return rows
```

## 实时预览

### 修改后立即刷新

```python
class VisualEditor:
    """可视化编辑器"""
    
    def __init__(self):
        self.process_data = {}
        self.on_change = None
    
    def load_process(self, process_data: dict) -> None:
        """加载流程数据"""
        self.process_data = process_data
        self._render()
    
    def update_activity(self, activity_id: str, updates: dict) -> None:
        """更新活动"""
        
        for activity in self.process_data.get('activities', []):
            if activity['activity_id'] == activity_id:
                activity.update(updates)
                break
        
        # 触发重新渲染
        if self.on_change:
            self.on_change(self.process_data)
        
        self._render()
    
    def update_gateway(self, gateway_id: str, updates: dict) -> None:
        """更新网关"""
        
        for gateway in self.process_data.get('gateways', []):
            if gateway['gateway_id'] == gateway_id:
                gateway.update(updates)
                break
        
        if self.on_change:
            self.on_change(self.process_data)
        
        self._render()
    
    def _render(self) -> None:
        """渲染流程图"""
        diagram_data = render_process(self.process_data)
        # 调用前端渲染引擎
        self._update_diagram(diagram_data)
```

## 导出功能

### 导出为图片或SVG

```python
def export_diagram(format: str) -> bytes:
    """导出流程图"""
    
    diagram_data = render_process(self.process_data)
    
    if format == 'svg':
        return _render_svg(diagram_data)
    elif format == 'png':
        svg_content = _render_svg(diagram_data)
        return _svg_to_png(svg_content)
    elif format == 'json':
        return json.dumps(diagram_data, ensure_ascii=False).encode('utf-8')
    else:
        raise ValueError(f"不支持的格式: {format}")
```

## 与其他模块的交互

| 模块 | 交互方式 | 数据传递 |
|------|---------|---------|
| 知识包生成模块 | 接收process.yaml | process.yaml → 流程图渲染 |
| 共创对话模块 | 生成文件后触发渲染 | 知识包 → 可视化展示 |
| 编译模块 | 修改后触发重新编译 | 修改后的process.yaml → 重新编译 |

## 核心技术栈

| 技术 | 用途 |
|------|------|
| D3.js | 流程图渲染 |
| React/Vue | 前端框架 |
| SVG | 图形格式 |

## 总结

可视化微调模块通过流程图渲染和属性编辑，让业务专家可以直观地查看和修改AI生成的工作流。它不是主创作界面，而是作为微调工具——AI完成大部分工作，业务专家只需做少量调整。