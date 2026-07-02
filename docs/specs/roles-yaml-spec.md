# roles.yaml 规范文档

## 概述

roles.yaml定义了工作流的**角色与权限**，包括角色定义、权限规则和角色继承关系。它是工作流权限控制的基础。

## 文件结构

```yaml
roles:
  version: "1.0"
  
  role_definitions:
    - role_id: "<角色ID>"
      role_name: "<角色名称>"
      description: "<角色描述>"
      permissions:
        - "<权限代码>"
      inherits_from:
        - "<父角色ID>"
  
  permission_definitions:
    - permission_id: "<权限代码>"
      permission_name: "<权限名称>"
      description: "<权限描述>"
  
  actor_mappings:
    - role_id: "<角色ID>"
      mapping_type: "<映射类型>"
      mapping_rule: "<映射规则>"
```

## 字段说明

### role_definitions

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| role_id | string | 是 | 角色ID，唯一 |
| role_name | string | 是 | 角色名称 |
| description | string | 否 | 角色描述 |
| permissions | list | 是 | 权限代码列表 |
| inherits_from | list | 否 | 父角色ID列表 |

### permission_definitions

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| permission_id | string | 是 | 权限代码，唯一 |
| permission_name | string | 是 | 权限名称 |
| description | string | 否 | 权限描述 |

### actor_mappings

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| role_id | string | 是 | 角色ID |
| mapping_type | string | 是 | 映射类型 |
| mapping_rule | string | 是 | 映射规则 |

## 映射类型

| 类型 | 说明 | 示例 |
|------|------|------|
| direct | 直接指定用户 | "user:zhangsan" |
| manager | 指定用户的上级 | "manager_of:${process.employee_id}" |
| department_head | 指定部门负责人 | "department_head_of:${process.employee_id}" |
| role | 指定角色成员 | "role:department_head" |
| custom | 自定义映射 | "custom:get_approver(${process.amount})" |

## 权限代码

| 权限代码 | 说明 |
|---------|------|
| workflow.start | 启动工作流 |
| workflow.cancel | 取消工作流 |
| workflow.view | 查看工作流 |
| workflow.edit | 编辑工作流 |
| task.execute | 执行任务 |
| task.view | 查看任务 |
| task.delegate | 委派任务 |
| data.read | 读取数据 |
| data.write | 写入数据 |

## 示例

```yaml
roles:
  version: "1.0"
  
  role_definitions:
    - role_id: "employee"
      role_name: "员工"
      description: "提交报销申请的员工"
      permissions:
        - "workflow.start"
        - "workflow.view"
        - "task.execute"
        - "task.view"
    
    - role_id: "direct_manager"
      role_name: "直接主管"
      description: "员工的直接上级"
      permissions:
        - "workflow.view"
        - "task.execute"
        - "task.view"
      inherits_from:
        - "employee"
    
    - role_id: "department_head"
      role_name: "部门经理"
      description: "部门负责人"
      permissions:
        - "workflow.view"
        - "workflow.cancel"
        - "task.execute"
        - "task.view"
        - "task.delegate"
      inherits_from:
        - "direct_manager"
    
    - role_id: "cfo"
      role_name: "财务总监"
      description: "财务部门负责人"
      permissions:
        - "workflow.view"
        - "workflow.cancel"
        - "task.execute"
        - "task.view"
        - "data.read"
        - "data.write"
    
    - role_id: "system"
      role_name: "系统"
      description: "系统自动执行的任务"
      permissions:
        - "task.execute"
        - "data.read"
        - "data.write"
  
  permission_definitions:
    - permission_id: "workflow.start"
      permission_name: "启动工作流"
      description: "允许启动新的工作流实例"
    
    - permission_id: "workflow.cancel"
      permission_name: "取消工作流"
      description: "允许取消正在运行的工作流实例"
    
    - permission_id: "workflow.view"
      permission_name: "查看工作流"
      description: "允许查看工作流实例"
    
    - permission_id: "task.execute"
      permission_name: "执行任务"
      description: "允许执行分配给自己的任务"
    
    - permission_id: "task.view"
      permission_name: "查看任务"
      description: "允许查看任务信息"
    
    - permission_id: "task.delegate"
      permission_name: "委派任务"
      description: "允许将任务委派给其他用户"
    
    - permission_id: "data.read"
      permission_name: "读取数据"
      description: "允许读取业务数据"
    
    - permission_id: "data.write"
      permission_name: "写入数据"
      description: "允许写入业务数据"
  
  actor_mappings:
    - role_id: "employee"
      mapping_type: "direct"
      mapping_rule: "${process.employee_id}"
    
    - role_id: "direct_manager"
      mapping_type: "manager"
      mapping_rule: "manager_of:${process.employee_id}"
    
    - role_id: "department_head"
      mapping_type: "department_head"
      mapping_rule: "department_head_of:${process.employee_id}"
    
    - role_id: "cfo"
      mapping_type: "role"
      mapping_rule: "role:cfo"
    
    - role_id: "system"
      mapping_type: "direct"
      mapping_rule: "system"
```

## 验证规则

| 规则 | 说明 |
|------|------|
| role_id唯一性 | role_definitions中的role_id必须唯一 |
| permission_id唯一性 | permission_definitions中的permission_id必须唯一 |
| inherits_from有效性 | inherits_from中的角色ID必须存在于role_definitions中 |
| permissions有效性 | permissions中的权限代码必须存在于permission_definitions中 |
| mapping_type有效性 | mapping_type必须是支持的映射类型 |
| actor_mappings完整性 | 每个role_definitions中的角色必须有对应的actor_mappings |