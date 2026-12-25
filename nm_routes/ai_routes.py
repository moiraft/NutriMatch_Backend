from typing import Any
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from nm_services.llm_service import run_ai

ai_router = APIRouter()


# 使用 Pydantic 自動驗證輸入格式（取代手動 if isinstance 檢查）
class ChatRequest(BaseModel):
    message: str = ""
    chat_history: list[dict[str, Any]] = Field(default_factory=list)
    

@ai_router.post("/chat_ai")
async def ai_api(payload: ChatRequest):
    message = payload.message.strip()
    chat_history = payload.chat_history

    if not message:
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "message": "請輸入訊息內容 (message 不能為空)"
            }
        )

    # 原生非同步呼叫 LLM 服務（共用同一個常駐 Event Loop，不再死鎖）
    try:
        result = await run_ai(message=message, chat_history=chat_history)
        return JSONResponse(status_code=200, content=result)

    except Exception as e:
        print(f"chat_ai 發生未預期錯誤: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "answer": "系統發生未預期錯誤，請稍後再試。",
                "recommend_products": [],
                "chat_history": chat_history
            }
        )
