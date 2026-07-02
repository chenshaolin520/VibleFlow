from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from pathlib import Path
import os
from dotenv import load_dotenv

from alphagent.agent.loop import CollaborativeDialogueAgent
from alphagent.validator.schema import ValidationGate
from alphagent.store.memory_store import MemoryStore

load_dotenv()

WEB_DIR = Path(__file__).resolve().parents[1] / "web" / "static"

app = FastAPI(title="AlphaAgent", version="0.3.0")
api = APIRouter(prefix="/api")

_agent: CollaborativeDialogueAgent | None = None
validator = ValidationGate()
store = MemoryStore()


def get_agent() -> CollaborativeDialogueAgent:
    global _agent
    if _agent is None:
        model = os.getenv("ALPHAGENT_MODEL")
        _agent = CollaborativeDialogueAgent.from_config(model=model)
    return _agent


class DialogueRequest(BaseModel):
    conversation_id: str = Field(description="对话ID")
    user_message: str = Field(description="用户消息")
    model: Optional[str] = Field(default=None, description="可选模型，格式 provider/model")


class DialogueResponse(BaseModel):
    conversation_id: str = Field(description="对话ID")
    agent_message: str = Field(description="Agent回复")
    collected_data: Dict[str, Any] = Field(description="当前收集的数据")
    is_valid: bool = Field(description="数据是否有效")
    validation_errors: List[Dict[str, Any]] = Field(description="验证错误")
    model: str = Field(description="使用的模型")


class ValidationRequest(BaseModel):
    conversation_id: str = Field(description="对话ID")


class ValidationResponse(BaseModel):
    conversation_id: str = Field(description="对话ID")
    valid: bool = Field(description="是否验证通过")
    errors: List[Dict[str, Any]] = Field(description="验证错误列表")
    error_count: int = Field(description="错误数量")
    error_summary: Dict[str, int] = Field(description="错误汇总")


@api.get("/health")
async def health():
    return {
        "message": "AlphaAgent API is running",
        "default_model": os.getenv("ALPHAGENT_MODEL"),
    }


@api.post("/chat", response_model=DialogueResponse)
async def chat(request: DialogueRequest):
    try:
        agent = (
            CollaborativeDialogueAgent.from_config(model=request.model)
            if request.model
            else get_agent()
        )
        state = store.load(request.conversation_id)
        collected_data = state.get("collected_data")
        messages = state.get("messages")

        result = agent.chat(
            conversation_id=request.conversation_id,
            user_message=request.user_message,
            collected_data=collected_data,
            messages=messages,
        )

        store.save(
            request.conversation_id,
            {
                "collected_data": result["collected_data"],
                "messages": result["messages"],
                "model": result["model"],
            },
        )

        validation_result = validator.validate(
            result["collected_data"].get("process_structure", {})
        )

        return DialogueResponse(
            conversation_id=request.conversation_id,
            agent_message=result["agent_message"],
            collected_data=result["collected_data"],
            is_valid=validation_result["valid"],
            validation_errors=validation_result["errors"],
            model=result["model"],
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@api.post("/validate", response_model=ValidationResponse)
async def validate(request: ValidationRequest):
    try:
        state = store.load(request.conversation_id)
        collected_data = state.get("collected_data", {})

        validation_result = validator.validate(
            collected_data.get("process_structure", {})
        )

        return ValidationResponse(
            conversation_id=request.conversation_id,
            valid=validation_result["valid"],
            errors=validation_result["errors"],
            error_count=validation_result["error_count"],
            error_summary=validation_result["error_summary"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@api.get("/conversations")
async def list_conversations():
    return {
        "conversations": store.list_conversations(),
        "count": store.get_conversation_count(),
    }


@api.get("/conversation/{conversation_id}")
async def get_conversation(conversation_id: str):
    state = store.load(conversation_id)
    if not state:
        raise HTTPException(status_code=404, detail="对话不存在")
    return state


@api.delete("/conversation/{conversation_id}")
async def delete_conversation(conversation_id: str):
    store.delete(conversation_id)
    return {"status": "success", "message": "对话已删除"}


app.include_router(api)

if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


@app.get("/")
async def index():
    index_file = WEB_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Web UI not found")
    return FileResponse(index_file)


if __name__ == "__main__":
    from alphagent.api.server import main

    main()
