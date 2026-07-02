# M3 - 工具清单管理模块

## 概述

工具清单管理模块是VibeFlow的**重要模块**，负责管理工具需求清单，作为业务-技术交接契约。业务专家描述系统集成需求，系统自动生成工具清单，技术同学拿到清单后开发实现。

## 核心能力

| 能力 | 描述 |
|------|------|
| **需求收集** | 从业务描述中提取工具需求 |
| **清单生成** | 生成标准化的工具清单 |
| **状态追踪** | 追踪工具开发状态 |
| **开发分配** | 分配开发者 |
| **实现回注** | 技术同学完成后回注实现信息 |

## 工具清单生命周期

```
pending → in_progress → implemented → tested → integrated → deprecated
```

### 状态定义

| 状态 | 含义 | 操作 |
|------|------|------|
| pending | 工具需求已定义，等待开发 | 分配开发者 |
| in_progress | 开发者正在实现 | 更新进度 |
| implemented | 工具已实现，等待测试 | 提交测试 |
| tested | 测试通过，等待集成 | 集成到编译层 |
| integrated | 工具已集成到工作流 | 可正常使用 |
| deprecated | 工具已废弃 | 删除或替换 |

## 工具清单格式

### tools.yaml结构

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

  workflow_tool_bindings:
    - task_id: "act_submit"
      tool_id: "tool_get_approver"
      input_mapping:
        employee_id: "${process.employee_id}"
        amount: "${process.amount}"
      output_mapping:
        approver_id: "${process.current_approver_id}"
        approver_name: "${process.current_approver_name}"
```

## 工具需求收集

### 从业务描述中提取工具需求

```python
from instructor import OpenAI
from pydantic import BaseModel, Field
from typing import List

client = OpenAI()

class ToolInput(BaseModel):
    name: str
    label: str
    description: str
    business_type: str
    required: bool = True
    business_rules: Optional[List[str]] = None

class ToolOutput(BaseModel):
    name: str
    label: str
    description: str
    business_type: str
    possible_values: Optional[List[str]] = None

class ErrorHandling(BaseModel):
    error_type: str
    description: str
    business_action: str

class ToolSpec(BaseModel):
    tool_id: str
    tool_name: str
    business_description: str
    business_inputs: List[ToolInput]
    business_outputs: List[ToolOutput]
    expected_behavior: List[str]
    error_handling: List[ErrorHandling]
    integration_details: dict

class ToolCollectionResult(BaseModel):
    tools: List[ToolSpec]
    bindings: List[dict]
    is_complete: bool
    follow_up_questions: List[str]

def collect_tools_node(state: DialogueState) -> DialogueState:
    """采集工具需求的节点"""
    
    prompt = f"""
你是一个企业系统集成分析师。请从用户描述中提取工具需求信息。

已有信息：
- 工作流名称：{state['workflow_spec'].get('workflow_name', '')}
- 已定义任务：{[a['activity_id'] for a in state['workflow_spec'].get('activities', [])]}

用户最新描述：{state['messages'][-1].content}

请识别：
1. 流程中需要哪些外部工具/系统能力？
2. 每个工具的业务目的是什么？
3. 业务上需要输入什么数据？
4. 业务上期望输出什么数据？
5. 预期的业务行为是什么？
6. 可能出现的业务错误有哪些？

输出格式要求：
- tools：工具需求列表
- bindings：任务与工具的绑定关系
- 如果信息不完整，在follow_up_questions中列出需要补充的问题
    """
    
    result = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": state['messages'][-1].content}
        ],
        response_model=ToolCollectionResult
    )
    
    return {
        **state,
        'collected_data': {
            **state['collected_data'],
            'tools': result.tools,
            'tool_bindings': result.bindings
        },
        'messages': [
            *state['messages'],
            f"已识别 {len(result.tools)} 个工具需求"
        ]
    }
```

## 开发状态管理

### 状态更新机制

```python
class ToolStatusManager:
    """工具状态管理器"""
    
    def update_status(self, tool_id: str, new_status: str, **kwargs) -> None:
        """更新工具状态"""
        tool = self._get_tool(tool_id)
        
        if new_status not in ['pending', 'in_progress', 'implemented', 
                               'tested', 'integrated', 'deprecated']:
            raise ValueError(f"无效状态: {new_status}")
        
        # 状态转换验证
        current_status = tool.get('development_status', 'pending')
        valid_transitions = {
            'pending': ['in_progress'],
            'in_progress': ['implemented', 'pending'],
            'implemented': ['tested', 'in_progress'],
            'tested': ['integrated', 'implemented'],
            'integrated': ['deprecated'],
            'deprecated': []
        }
        
        if new_status not in valid_transitions.get(current_status, []):
            raise ValueError(f"状态转换不允许: {current_status} → {new_status}")
        
        tool['development_status'] = new_status
        
        # 处理额外参数
        if new_status == 'in_progress':
            tool['developer_assigned'] = kwargs.get('developer', '')
            tool['started_at'] = datetime.now().isoformat()
        
        if new_status == 'integrated':
            tool['implementation_details'] = kwargs.get('implementation_details', {})
            tool['integrated_at'] = datetime.now().isoformat()
    
    def get_pending_tools(self) -> list:
        """获取所有pending状态的工具"""
        return [tool for tool in self.tools if tool['development_status'] == 'pending']
    
    def get_integrated_tools(self) -> list:
        """获取所有integrated状态的工具"""
        return [tool for tool in self.tools if tool['development_status'] == 'integrated']
```

## 工具实现回注

### 技术同学完成后回注实现信息

```python
def inject_implementation(tool_id: str, implementation_details: dict) -> None:
    """回注工具实现信息"""
    tool = _get_tool(tool_id)
    
    tool['implementation_details'] = {
        'skill_path': implementation_details.get('skill_path', ''),
        'function_name': implementation_details.get('function_name', ''),
        'python_module': implementation_details.get('python_module', ''),
        'dependencies': implementation_details.get('dependencies', []),
        'api_endpoint': implementation_details.get('api_endpoint', ''),
        'authentication': implementation_details.get('authentication', '')
    }
    
    tool['development_status'] = 'integrated'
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
```

## 工具绑定管理

### 任务与工具的绑定关系

```python
class ToolBindingManager:
    """工具绑定管理器"""
    
    def add_binding(self, task_id: str, tool_id: str, 
                   input_mapping: dict, output_mapping: dict) -> None:
        """添加任务与工具的绑定"""
        
        binding = {
            'task_id': task_id,
            'tool_id': tool_id,
            'input_mapping': input_mapping,
            'output_mapping': output_mapping
        }
        
        self.workflow_tool_bindings.append(binding)
    
    def get_binding_for_task(self, task_id: str) -> dict:
        """获取任务的工具绑定"""
        for binding in self.workflow_tool_bindings:
            if binding['task_id'] == task_id:
                return binding
        return None
    
    def validate_bindings(self) -> list:
        """验证绑定的有效性"""
        errors = []
        
        for binding in self.workflow_tool_bindings:
            task_id = binding['task_id']
            tool_id = binding['tool_id']
            
            # 检查任务是否存在
            if task_id not in self._get_all_task_ids():
                errors.append({
                    'field': f'bindings[*].task_id',
                    'message': f"任务 '{task_id}' 不存在",
                    'severity': 'error'
                })
            
            # 检查工具是否存在
            if tool_id not in self._get_all_tool_ids():
                errors.append({
                    'field': f'bindings[*].tool_id',
                    'message': f"工具 '{tool_id}' 不存在",
                    'severity': 'error'
                })
        
        return errors
```

## 与其他模块的交互

| 模块 | 交互方式 | 数据传递 |
|------|---------|---------|
| 共创对话模块 | 接收工具需求 | collected_data → tools.yaml |
| 知识包生成模块 | 提供tools.yaml | tools.yaml → 知识包 |
| 编译模块 | 提供已实现的工具 | tools.yaml → 工具注入 |

## 核心技术栈

| 技术 | 用途 |
|------|------|
| Instructor | 结构化提取 |
| Pydantic | 数据验证 |
| PyYAML | 文件读写 |

## 总结

工具清单管理模块通过标准化的工具清单，实现了业务-技术的无缝交接。业务专家描述系统集成需求，系统自动生成工具清单，技术同学拿到清单后开发实现。同时，Mock Tool机制确保工作流可以在工具未实现的情况下先跑起来。