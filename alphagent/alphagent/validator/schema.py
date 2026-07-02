from pydantic import BaseModel, Field, ValidationError
from typing import List, Optional
from typing_extensions import Annotated
import json

from alphagent.collector.normalize import normalize_collected_data
from alphagent.validator.cross_validation import validate_cross_file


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


class StartEvent(BaseModel):
    event_id: str = Field(description="事件ID")
    event_type: str = Field(description="事件类型")


class EndEvent(BaseModel):
    event_id: str = Field(description="事件ID")
    event_type: str = Field(description="事件类型")


class ProcessSpec(BaseModel):
    process_id: str = Field(description="流程ID")
    process_name: str = Field(description="流程名称")
    version: str = "1.0"
    description: str = ""
    start_events: List[StartEvent] = []
    end_events: List[EndEvent] = []
    activities: List[Activity] = []
    gateways: List[Gateway] = []
    connections: List[Connection] = []


def validate_schema(data: dict) -> tuple:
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


def validate_consistency(data: dict) -> list:
    errors = []
    activities = data.get('activities', [])
    activity_ids = [a.get('activity_id') for a in activities if isinstance(a, dict)]
    
    if len(activity_ids) != len(set(activity_ids)):
        duplicates = [id for id in activity_ids if activity_ids.count(id) > 1]
        errors.append({
            'type': 'duplicate_id',
            'message': f"活动ID重复: {list(set(duplicates))}",
            'severity': 'error'
        })
    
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


def _get_reachable_nodes(data: dict) -> set:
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


def validate_static_analysis(data: dict) -> dict:
    errors = []
    
    reachable_nodes = _get_reachable_nodes(data)
    end_nodes = [e.get('event_id') for e in data.get('end_events', [])]
    
    unreachable = [n for n in end_nodes if n and n not in reachable_nodes]
    if unreachable:
        errors.append({
            'type': 'unreachable_node',
            'message': f"以下结束节点不可达: {unreachable}",
            'severity': 'error'
        })
    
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


class ValidationGate:
    def validate(self, data: dict) -> dict:
        all_errors = []
        
        _, schema_errors = validate_schema(data)
        if schema_errors:
            all_errors.extend(schema_errors)
        
        consistency_errors = validate_consistency(data)
        if consistency_errors:
            all_errors.extend(consistency_errors)
        
        dry_run_result = validate_static_analysis(data)
        if not dry_run_result['valid']:
            all_errors.extend(dry_run_result['errors'])
        
        blocking_errors = [e for e in all_errors if e.get('severity', 'error') != 'warning']
        
        return {
            'valid': len(blocking_errors) == 0,
            'errors': all_errors,
            'error_count': len(blocking_errors),
            'warning_count': len(all_errors) - len(blocking_errors),
            'error_summary': self._summarize_errors(all_errors)
        }
    
    def _summarize_errors(self, errors: list) -> dict:
        summary = {
            'missing_field': 0,
            'invalid_reference': 0,
            'duplicate_id': 0,
            'type_mismatch': 0,
            'schema_error': 0,
            'unreachable_node': 0,
            'isolated_node': 0,
            'potential_cycle': 0,
            'invalid_actor': 0,
            'workflow_id_mismatch': 0,
        }
        
        for error in errors:
            error_type = error.get('type', 'unknown')
            if error_type in summary:
                summary[error_type] += 1
        
        return summary

    def validate_collected_data(self, collected_data: dict) -> dict:
        normalized = normalize_collected_data(collected_data)
        process_result = self.validate(normalized.get("process_structure", {}))
        cross_errors = validate_cross_file(normalized)
        all_errors = process_result["errors"] + cross_errors
        blocking_errors = [e for e in all_errors if e.get("severity", "error") != "warning"]
        return {
            "valid": len(blocking_errors) == 0,
            "errors": all_errors,
            "error_count": len(blocking_errors),
            "warning_count": len(all_errors) - len(blocking_errors),
            "error_summary": self._summarize_errors(all_errors),
        }
