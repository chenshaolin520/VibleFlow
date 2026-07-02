# data-schema.json 规范文档

## 概述

data-schema.json定义了工作流的**数据模型**，包括流程级别的输入输出数据结构。它是数据验证和类型安全的基础。

## 文件结构

```json
{
  "version": "1.0",
  "workflow_id": "<流程ID>",
  "inputs": {
    "<字段名>": {
      "type": "<数据类型>",
      "required": true,
      "description": "<字段描述>",
      "validation": {
        "min": <最小值>,
        "max": <最大值>,
        "pattern": "<正则表达式>",
        "enum": ["<值1>", "<值2>"]
      }
    }
  },
  "outputs": {
    "<字段名>": {
      "type": "<数据类型>",
      "description": "<字段描述>"
    }
  },
  "state": {
    "<字段名>": {
      "type": "<数据类型>",
      "description": "<字段描述>",
      "default": "<默认值>"
    }
  }
}
```

## 字段说明

### 顶层字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| version | string | 是 | 版本号 |
| workflow_id | string | 是 | 流程ID，与process.yaml中的process_id对应 |
| inputs | object | 是 | 流程输入数据结构 |
| outputs | object | 是 | 流程输出数据结构 |
| state | object | 否 | 流程状态数据结构 |

### inputs/outputs/state字段定义

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| type | string | 是 | 数据类型 |
| required | boolean | 否 | 是否必填，默认true（仅inputs有效） |
| description | string | 否 | 字段描述 |
| validation | object | 否 | 验证规则（仅inputs有效） |
| default | string | 否 | 默认值（仅state有效） |

### validation字段

| 字段 | 类型 | 说明 |
|------|------|------|
| min | number | 最小值 |
| max | number | 最大值 |
| pattern | string | 正则表达式 |
| enum | array | 枚举值列表 |

## 数据类型

| 类型 | 说明 | 示例 |
|------|------|------|
| string | 字符串 | "abc" |
| number | 数字 | 123.45 |
| integer | 整数 | 123 |
| boolean | 布尔值 | true, false |
| date | 日期 | "2026-06-30" |
| datetime | 日期时间 | "2026-06-30T10:00:00Z" |
| enum | 枚举 | {"type": "enum", "values": ["a", "b"]} |
| object | 对象 | {"key": "value"} |
| array | 数组 | [1, 2, 3] |
| reference | 引用 | {"type": "reference", "ref": "employee"} |

## 示例

```json
{
  "version": "1.0",
  "workflow_id": "wf_expense_approval",
  "inputs": {
    "employee_id": {
      "type": "string",
      "required": true,
      "description": "员工ID",
      "validation": {
        "pattern": "^EMP\\d{6}$"
      }
    },
    "amount": {
      "type": "number",
      "required": true,
      "description": "报销金额（单位：元）",
      "validation": {
        "min": 0.01,
        "max": 10000
      }
    },
    "reason": {
      "type": "string",
      "required": true,
      "description": "报销原因"
    },
    "expense_type": {
      "type": "enum",
      "required": true,
      "description": "费用类型",
      "validation": {
        "enum": ["travel", "meal", "office_supplies", "entertainment", "other"]
      }
    },
    "receipts": {
      "type": "array",
      "required": false,
      "description": "发票列表",
      "items": {
        "type": "object",
        "properties": {
          "receipt_id": {"type": "string"},
          "amount": {"type": "number"},
          "date": {"type": "date"}
        }
      }
    }
  },
  "outputs": {
    "application_id": {
      "type": "string",
      "description": "申请ID"
    },
    "final_status": {
      "type": "enum",
      "description": "最终状态",
      "values": ["approved", "rejected", "cancelled"]
    },
    "total_amount": {
      "type": "number",
      "description": "总金额"
    },
    "approval_history": {
      "type": "array",
      "description": "审批历史",
      "items": {
        "type": "object",
        "properties": {
          "approver_id": {"type": "string"},
          "approver_name": {"type": "string"},
          "approval_result": {"type": "enum", "values": ["approved", "rejected"]},
          "approval_comment": {"type": "string"},
          "approved_at": {"type": "datetime"}
        }
      }
    }
  },
  "state": {
    "current_approver_id": {
      "type": "string",
      "description": "当前审批人ID",
      "default": ""
    },
    "current_approver_name": {
      "type": "string",
      "description": "当前审批人姓名",
      "default": ""
    },
    "approval_count": {
      "type": "integer",
      "description": "已审批次数",
      "default": 0
    },
    "status": {
      "type": "enum",
      "description": "流程状态",
      "values": ["submitted", "pending", "approved", "rejected"],
      "default": "submitted"
    }
  }
}
```

## 验证规则

| 规则 | 说明 |
|------|------|
| workflow_id一致性 | workflow_id必须与process.yaml中的process_id一致 |
| 字段名唯一性 | inputs、outputs、state中的字段名必须唯一 |
| 类型有效性 | type必须是支持的数据类型 |
| 枚举值有效性 | enum类型必须有values数组 |
| 数组类型有效性 | array类型必须有items定义 |
| 引用有效性 | reference类型的ref必须指向有效的数据模型 |