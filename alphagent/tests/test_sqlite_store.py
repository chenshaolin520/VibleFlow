from alphagent.store.sqlite_store import SQLiteStore


class TestSQLiteStore:
    def test_save_load_delete(self, tmp_path):
        db_path = tmp_path / "test.db"
        store = SQLiteStore(db_path)

        store.save("conv-1", {"collected_data": {"basic_info": {"workflow_name": "测试"}}})
        state = store.load("conv-1")
        assert state["collected_data"]["basic_info"]["workflow_name"] == "测试"

        store.save("conv-1", {"messages": []})
        state = store.load("conv-1")
        assert "messages" in state
        assert state["collected_data"]["basic_info"]["workflow_name"] == "测试"

        assert store.get_conversation_count() == 1
        store.delete("conv-1")
        assert store.load("conv-1") == {}
        assert store.get_conversation_count() == 0

    def test_list_conversations(self, tmp_path):
        store = SQLiteStore(tmp_path / "test.db")
        store.save("a", {"messages": []})
        store.save("b", {"messages": []})
        assert set(store.list_conversations()) == {"a", "b"}
