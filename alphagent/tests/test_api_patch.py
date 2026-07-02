from alphagent.agent.loop import default_collected_data


def test_patch_conversation_data(client, memory_store):
    memory_store.save("conv-patch", {"collected_data": default_collected_data()})

    response = client.patch(
        "/api/conversation/conv-patch/data",
        json={
            "field_path": "basic_info.workflow_name",
            "value": "报销审批流程",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["collected_data"]["process_structure"]["process_name"] == "报销审批流程"
    assert "checklist" in body


def test_patch_missing_conversation(client, memory_store):
    del memory_store
    response = client.patch(
        "/api/conversation/missing/data",
        json={"field_path": "basic_info.workflow_name", "value": "x"},
    )
    assert response.status_code == 404


def test_flow_diagram_endpoint(client, memory_store):
    data = default_collected_data()
    data["process_structure"]["activities"] = [
        {
            "activity_id": "act_submit",
            "activity_name": "提交",
            "activity_type": "user_task",
            "actor": "employee",
        }
    ]
    data["process_structure"]["connections"] = [
        {"from": "event_start", "to": "act_submit"},
    ]
    memory_store.save("conv-flow", {"collected_data": data})

    response = client.get("/api/conversation/conv-flow/flow-diagram")
    assert response.status_code == 200
    assert "flowchart TD" in response.json()["mermaid"]
