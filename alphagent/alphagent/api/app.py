from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from pathlib import Path
import os
from dotenv import load_dotenv

from alphagent.agent.loop import CollaborativeDialogueAgent
from alphagent.collector.checklist import CompletenessChecklist
from alphagent.collector.normalize import normalize_collected_data
from alphagent.collector.updater import DataUpdater
from alphagent.exporter.flow_diagram import to_mermaid
from alphagent.exporter.knowledge_kit import export_knowledge_kit
from alphagent.store.factory import get_store
from alphagent.validator.error_handler import ErrorHandler
from alphagent.validator.schema import ValidationGate

load_dotenv()

WEB_DIR = Path(__file__).resolve().parents[1] / "web" / "static"

app = FastAPI(title="AlphaAgent", version="0.4.0")
api = APIRouter(prefix="/api")

_agent: CollaborativeDialogueAgent | None = None
validator = ValidationGate()
store = get_store()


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
    checklist: Dict[str, Any] = Field(description="完整性清单")
    is_complete: bool = Field(description="MVP字段是否收集完成")
    is_valid: bool = Field(description="流程结构是否验证通过")
    validation_errors: List[Dict[str, Any]] = Field(description="验证错误")
    follow_up_hint: Optional[str] = Field(default=None, description="验证失败时的追问建议")
    model: str = Field(description="使用的模型")


class ValidationRequest(BaseModel):
    conversation_id: str = Field(description="对话ID")


class ValidationResponse(BaseModel):
    conversation_id: str = Field(description="对话ID")
    valid: bool = Field(description="是否验证通过")
    errors: List[Dict[str, Any]] = Field(description="验证错误列表")
    error_count: int = Field(description="错误数量")
    error_summary: Dict[str, int] = Field(description="错误汇总")
    follow_up_hint: Optional[str] = Field(default=None, description="追问建议")


class PatchDataRequest(BaseModel):
    field_path: str = Field(description="字段路径")
    value: Any = Field(description="字段值")


class PatchDataResponse(BaseModel):
    conversation_id: str
    collected_data: Dict[str, Any]
    checklist: Dict[str, Any]
    is_complete: bool
    is_valid: bool
    validation_errors: List[Dict[str, Any]]
    follow_up_hint: Optional[str] = None


@api.get("/health")
async def health():
    return {
        "message": "AlphaAgent API is running",
        "default_model": os.getenv("ALPHAGENT_MODEL"),
        "store": os.getenv("ALPHAGENT_STORE", "sqlite"),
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
                "checklist": result["checklist"],
            },
        )

        validation_result = result["validation_result"]
        follow_up_hint = ErrorHandler.generate_follow_up_for_errors(validation_result["errors"])

        return DialogueResponse(
            conversation_id=request.conversation_id,
            agent_message=result["agent_message"],
            collected_data=result["collected_data"],
            checklist=result["checklist"],
            is_complete=result["is_complete"],
            is_valid=result["is_valid"],
            validation_errors=validation_result["errors"],
            follow_up_hint=follow_up_hint,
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
        collected_data = normalize_collected_data(state.get("collected_data", {}))

        validation_result = validator.validate_collected_data(collected_data)
        follow_up_hint = ErrorHandler.generate_follow_up_for_errors(validation_result["errors"])

        return ValidationResponse(
            conversation_id=request.conversation_id,
            valid=validation_result["valid"],
            errors=validation_result["errors"],
            error_count=validation_result["error_count"],
            error_summary=validation_result["error_summary"],
            follow_up_hint=follow_up_hint,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@api.get("/export/{conversation_id}")
async def export_conversation(conversation_id: str):
    state = store.load(conversation_id)
    if not state:
        raise HTTPException(status_code=404, detail="对话不存在")

    files = export_knowledge_kit(state.get("collected_data", {}))
    if not files:
        raise HTTPException(status_code=400, detail="暂无可导出的知识包内容")

    return {
        "conversation_id": conversation_id,
        "files": files,
    }


@api.patch("/conversation/{conversation_id}/data", response_model=PatchDataResponse)
async def patch_conversation_data(conversation_id: str, request: PatchDataRequest):
    state = store.load(conversation_id)
    if not state:
        raise HTTPException(status_code=404, detail="对话不存在")

    collected_data = state.get("collected_data") or {}
    updater = DataUpdater()
    collected_data = normalize_collected_data(
        updater.update(collected_data, request.field_path, request.value)
    )
    checklist = CompletenessChecklist.from_collected_data(collected_data)
    validation_result = validator.validate_collected_data(collected_data)
    follow_up_hint = ErrorHandler.generate_follow_up_for_errors(validation_result["errors"])

    store.save(
        conversation_id,
        {
            "collected_data": collected_data,
            "checklist": checklist,
        },
    )

    return PatchDataResponse(
        conversation_id=conversation_id,
        collected_data=collected_data,
        checklist=checklist,
        is_complete=CompletenessChecklist.is_complete(checklist),
        is_valid=validation_result["valid"],
        validation_errors=validation_result["errors"],
        follow_up_hint=follow_up_hint,
    )


@api.get("/conversation/{conversation_id}/flow-diagram")
async def get_flow_diagram(conversation_id: str):
    state = store.load(conversation_id)
    if not state:
        raise HTTPException(status_code=404, detail="对话不存在")

    collected_data = normalize_collected_data(state.get("collected_data", {}))
    process = collected_data.get("process_structure", {})
    return {
        "conversation_id": conversation_id,
        "mermaid": to_mermaid(process),
    }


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
    return FileResponse(
        index_file,
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


if __name__ == "__main__":
    from alphagent.api.server import main

    main()
