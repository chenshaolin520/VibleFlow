from alphagent.collector.graph_transformer import GraphTransformer
from alphagent.agent.loop import default_collected_data


class TestGraphTransformer:
    def test_delete_activity_reconnects(self):
        data = default_collected_data()
        data["process_structure"]["activities"] = [
            {"activity_id": "act_a", "activity_name": "A", "activity_type": "user_task", "actor": "employee"},
            {"activity_id": "act_b", "activity_name": "B", "activity_type": "user_task", "actor": "manager"},
        ]
        data["process_structure"]["connections"] = [
            {"from": "event_start", "to": "act_a"},
            {"from": "act_a", "to": "act_b"},
            {"from": "act_b", "to": "event_end"},
        ]
        result = GraphTransformer.delete_activity(data, "act_a")
        activities = result["process_structure"]["activities"]
        assert len(activities) == 1
        assert activities[0]["activity_id"] == "act_b"
        connections = result["process_structure"]["connections"]
        assert any(c.get("from") == "event_start" and c.get("to") == "act_b" for c in connections)

    def test_insert_activity_after(self):
        data = default_collected_data()
        data["process_structure"]["activities"] = [
            {"activity_id": "act_a", "activity_name": "A", "activity_type": "user_task", "actor": "employee"},
        ]
        data["process_structure"]["connections"] = [
            {"from": "event_start", "to": "act_a"},
            {"from": "act_a", "to": "event_end"},
        ]
        new_activity = {
            "activity_id": "act_b",
            "activity_name": "B",
            "activity_type": "user_task",
            "actor": "manager",
        }
        result = GraphTransformer.insert_activity(data, new_activity, "act_a")
        assert len(result["process_structure"]["activities"]) == 2
        conns = result["process_structure"]["connections"]
        assert any(c.get("from") == "act_a" and c.get("to") == "act_b" for c in conns)
        assert any(c.get("from") == "act_b" and c.get("to") == "event_end" for c in conns)
