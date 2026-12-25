import config
from nm_tools import product_tools, knowledge_tools
from nm_prompt import system_prompt


import json
import asyncio
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage,HumanMessage,ToolMessage, AIMessage, BaseMessage
from langsmith import traceable



llm = ChatOpenAI(
    model=config.OPENAI_MODEL,
    api_key=config.OPENAI_API_KEY,
    temperature=0
)

all_tools = product_tools + knowledge_tools
llm_with_tools = llm.bind_tools(all_tools, parallel_tool_calls=False)

# 依工具名稱建立查找表
tool_map = {tool.name: tool for tool in all_tools}


def _convert_history_to_messages(chat_history: list[dict[str, str]], max_turns: int = 5) -> list[BaseMessage]:
    """
    將前端或資料庫傳來的對話紀錄轉換為 LangChain Message 物件。
    預期格式: [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
    """
    recent_history = chat_history[-(max_turns * 2):] if chat_history else []
    
    converted_messages: list[BaseMessage] = []
    for msg in recent_history:
        role = msg.get("role")
        content = msg.get("content", "")
        if role == "user":
            converted_messages.append(HumanMessage(content=content))
        elif role == "assistant":
            converted_messages.append(AIMessage(content=content))
            
    return converted_messages


async def _execute_single_tool(tool_call: dict):
    """獨立封裝單一工具的非同步執行與錯誤處理"""
    tool_name = tool_call["name"]
    tool_args = tool_call["args"]
    tool_id = tool_call["id"]

    # 記錄模型觸發了哪個工具與參數
    print(f"[Tool Call] 呼叫工具: {tool_name} | 參數: {json.dumps(tool_args, ensure_ascii=False)}")    

    selected_tool = tool_map.get(tool_name)
    if selected_tool is None:
        return tool_name, tool_id, {"status": "error", "message": "找不到指定的工具"}

    try:

        tool_output = await selected_tool.ainvoke(tool_args)
    except Exception as e:
        print(f"工具 {tool_name} 執行失敗: {e}")
        tool_output = {"status": "error", "message": "工具執行失敗,請稍後再試"}

    return tool_name, tool_id, tool_output

@traceable(name="API_Chat_Request", run_type="chain")
async def run_ai(message: str, chat_history: list[dict[str, str]] | None = None):
    """
    執行 LLM、Tool Calling 與最終回答流程（支援多輪對話記憶）。
       
    Args:
        message: 使用者當前的輸入訊息
        chat_history: 過去的對話紀錄，格式為 [{"role": "user"|"assistant", "content": "..."}]
   """
    if chat_history is None:
      chat_history = []

    messages: list[BaseMessage] = [SystemMessage(content=system_prompt)]
    messages.extend(_convert_history_to_messages(chat_history, max_turns=5))
    messages.append(HumanMessage(content=message))

    # 限制工具執行的輪數,避免無限循環
    max_iterations = 5
    frontend_recommendation = []
    
    print(f"LLM 思考中... 收到訊息: {message}")
    for _ in range(max_iterations):
        ai_message = await llm_with_tools.ainvoke(messages)
        messages.append(ai_message)

        # 【正常結束點】 如果模型沒有要求執行工具,代表可以直接回答
        if not ai_message.tool_calls:
            final_answer = ai_message.content
            
            updated_history = chat_history + [
                {"role": "user", "content": message},
                {"role": "assistant", "content": final_answer}
            ]
            
            return {
                "status": "success",
                "answer": final_answer,
                "recommend_products": frontend_recommendation,
                "chat_history": updated_history
            }
        
        # 使用 asyncio.gather 平行執行所有被呼叫的工具
        tasks = [_execute_single_tool(tc) for tc in ai_message.tool_calls]
        results = await asyncio.gather(*tasks)

        for tool_name, tool_id, tool_output in results:
            # 若工具觸發 error handler 回傳 str，自動統一包裝成 dict
            if not isinstance(tool_output, dict):
                tool_output = {
                    "llm_output": str(tool_output),
                    "frontend_output": None
                }

            # 1. 檢查是否包含需要給前端的資料（例如商品卡片資料）
            if tool_output.get("frontend_output"):
                frontend_recommendation.extend(tool_output["frontend_output"])
      
            # 2. 取得要給 LLM 的資料（若有拆分就拿 llm_output，否則拿整個 dict）
            raw_llm_data = tool_output.get("llm_output", tool_output)
      
            # 3. 統一序列化為 JSON 字串給 ToolMessage（若 llm_output 已是字串則直接保留）
            llm_content = (
                raw_llm_data
                if isinstance(raw_llm_data, str)
                else json.dumps(raw_llm_data, ensure_ascii=False, default=str)
            )
      
            print(f"[Tool Result -> LLM] 工具: {tool_name} | 內容: {llm_content}")
            messages.append(ToolMessage(content=llm_content, tool_call_id=tool_id))
            
            
    # 【異常防呆結束點】跑滿 5 輪迴圈都還沒產出最終回答才會走到這裡
    return {
        "status": "error",
        "answer": "抱歉，處理您的問題時步驟過多，請嘗試換個方式詢問。",
        "recommend_products": frontend_recommendation,
        "chat_history": chat_history
    }