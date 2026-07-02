from alphagent.exporter.knowledge_kit import export_knowledge_kit
from alphagent.agent.loop import default_collected_data


class TestExporterExtended:
    def test_export_events_and_data_schema(self):
        data = default_collected_data()
        data["process_structure"] = {
            "process_id": "wf_expense",
            "process_name": "报销",
        }
        data["events"] = {
            "timer_events": [{"event_id": "daily_check", "cron": "0 9 * * *"}]
        }
        data["data_model"] = {
            "version": "1.0",
            "workflow_id": "wf_expense",
            "inputs": {"amount": {"type": "number", "required": True}},
            "outputs": {},
        }
        data["rules"] = {
            "sla_rules": [{"rule_id": "sla_manager", "max_duration": "3 days"}]
        }
        kit = export_knowledge_kit(data)
        assert "events.yaml" in kit
        assert "data-schema.json" in kit
        assert "sla-rules.yaml" in kit
        assert "amount" in kit["data-schema.json"]
