"""智能客服系统后端入口。"""

import json
import uuid
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.config import config
from app.core.conversation import ConversationManager
from app.services.langchain_service import LangChainChatService

# 对话历史管理器：按 session_id 隔离
conversation_manager = ConversationManager(max_history=config.MAX_HISTORY)

# LangChain 对话服务
langchain_service: LangChainChatService | None
if config.DEEPSEEK_API_KEY:
    langchain_service = LangChainChatService(
        api_key=config.DEEPSEEK_API_KEY,
        base_url=config.DEEPSEEK_BASE_URL,
        model=config.DEEPSEEK_MODEL,
        conversation_manager=conversation_manager,
        temperature=config.DEFAULT_TEMPERATURE,
        max_tool_rounds=config.MAX_TOOL_ROUNDS,
    )
else:
    langchain_service = None


@asynccontextmanager
async def lifespan(_: FastAPI):
    if langchain_service is not None:
        print("✅ DeepSeek API 配置成功")
        print(f"🚀 大模型：{config.DEEPSEEK_MODEL} | 服务地址：{config.DEEPSEEK_BASE_URL}")
    else:
        print("⚠️ 未设置 DEEPSEEK_API_KEY，请在 day04/.env 中配置")
    yield


app = FastAPI(
    title="智能客服系统",
    description="第一周项目整合：FastAPI + DeepSeek + LangChain + Function Calling + Streamlit",
    version="4.0.0",
    lifespan=lifespan,
)

# 允许本地前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501",
        f"http://localhost:{config.FRONTEND_PORT}",
        f"http://127.0.0.1:{config.FRONTEND_PORT}",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    """对话请求体"""

    message: str = Field(..., min_length=1, max_length=1000, description="用户消息")
    session_id: str | None = Field(None, description="会话ID，可选")
    temperature: float = Field(
        config.DEFAULT_TEMPERATURE,
        ge=0,
        le=2,
        description="温度参数",
    )


def success_response(data=None, msg="success"):
    """统一成功响应：code=0"""
    return {"code": 0, "msg": msg, "data": data}


def error_response(code: int, msg: str, data=None):
    """统一错误响应：code 非 0"""
    return {"code": code, "msg": msg, "data": data}


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Pydantic 参数校验失败 → 400 统一结构"""
    errors = [
        {"field": ".".join(str(x) for x in e["loc"]), "msg": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(
        status_code=400,
        content=error_response(400, "请求参数校验失败", errors),
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """主动抛出的 HTTPException → 统一结构"""
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(exc.status_code, str(exc.detail)),
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """未知异常 → 500 统一结构"""
    return JSONResponse(
        status_code=500,
        content=error_response(500, f"服务器内部错误: {str(exc)}"),
    )


@app.get("/")
def root():
    return success_response(
        data={
            "service": "智能客服系统",
            "version": "4.0.0",
            "status": "running",
        }
    )


@app.get("/health")
def health():
    return success_response(
        data={
            "status": "healthy",
            "model": config.DEEPSEEK_MODEL,
            "api_key_configured": langchain_service is not None,
            "active_sessions": conversation_manager.get_session_count(),
        }
    )


@app.post("/api/chat")
def chat_api(request: ChatRequest):
    """同步对话接口。"""
    if langchain_service is None:
        raise HTTPException(
            status_code=500,
            detail="LangChain 服务未初始化，请检查 DEEPSEEK_API_KEY",
        )

    session_id = request.session_id or str(uuid.uuid4())

    try:
        reply = langchain_service.chat(
            session_id=session_id,
            message=request.message,
            temperature=request.temperature,
        )
        return success_response(
            data={
                "reply": reply,
                "session_id": session_id,
            }
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"对话服务异常: {exc}") from exc


@app.post("/api/chat/stream")
def chat_stream(request: ChatRequest):
    """流式对话接口：SSE 逐块返回。"""
    if langchain_service is None:
        raise HTTPException(status_code=500, detail="LangChain 服务未初始化")

    session_id = request.session_id or str(uuid.uuid4())

    def generate():
        try:
            for chunk in langchain_service.stream_chat(
                session_id=session_id,
                message=request.message,
                temperature=request.temperature,
            ):
                payload = {"content": chunk, "done": False}
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

            done_payload = {
                "content": "[DONE]",
                "done": True,
                "session_id": session_id,
            }
            yield f"data: {json.dumps(done_payload, ensure_ascii=False)}\n\n"
        except Exception as exc:
            err_payload = {
                "content": f"❌ 流式对话异常: {exc}",
                "done": True,
                "session_id": session_id,
            }
            yield f"data: {json.dumps(err_payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.api_route("/api/chat/reset", methods=["GET", "POST"])
def reset_chat(session_id: str = Query("default", description="要重置的会话ID")):
    """清空指定 session 的对话历史。"""
    conversation_manager.clear_session(session_id)
    return success_response(
        data={"session_id": session_id},
        msg="会话历史已重置",
    )


if __name__ == "__main__":
    if langchain_service is None:
        print("⚠️ 请先在 day04/.env 中配置 DEEPSEEK_API_KEY")
    else:
        print("✅ DeepSeek + LangChain 配置成功")
        print(f"🚀 启动服务：uvicorn app.main:app --reload --port {config.PORT}")
    uvicorn.run(app, host=config.HOST, port=config.PORT)
