from typing import Dict, Any, Optional


class MemoryStore:
    def __init__(self):
        self.conversations: Dict[str, Dict[str, Any]] = {}
    
    def save(self, conversation_id: str, data: Dict[str, Any]) -> None:
        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = {}
        
        self.conversations[conversation_id].update(data)
    
    def load(self, conversation_id: str) -> Dict[str, Any]:
        return self.conversations.get(conversation_id, {})
    
    def delete(self, conversation_id: str) -> None:
        if conversation_id in self.conversations:
            del self.conversations[conversation_id]
    
    def list_conversations(self) -> list:
        return list(self.conversations.keys())
    
    def get_conversation_count(self) -> int:
        return len(self.conversations)
