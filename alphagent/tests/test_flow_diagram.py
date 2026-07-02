from alphagent.exporter.flow_diagram import to_mermaid
from alphagent.agent.loop import default_collected_data


class TestFlowDiagram:
    def test_to_mermaid_renders_nodes_and_edges(self):
        data = default_collected_data()
        data["process_structure"] = {
            "start_events": [{"event_id": "event_start", "event_type": "message"}],
            "end_events": [{"event_id": "event_end", "event_type": "message"}],
            "activities": [
                {
                    "activity_id": "act_submit",
                    "activity_name": "提交报销",
                    "activity_type": "user_task",
                    "actor": "employee",
                }
            ],
            "connections": [
                {"from": "event_start", "to": "act_submit"},
                {"from": "act_submit", "to": "event_end"},
            ],
        }
        diagram = to_mermaid(data["process_structure"])
        assert "flowchart TD" in diagram
        assert "act_submit" in diagram
        assert "event_start" in diagram
