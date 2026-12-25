# -*- coding: utf-8 -*-
from pydantic import ValidationError
from langchain_core.tools import ToolException



def _params_validation_handler(error: ValidationError) -> str:
    """
    所有工具共用的參數驗證錯誤處理器
    """
    errors = error.errors()
    if errors:
        first_error_msg = errors[0].get("msg", "參數格式不正確")
        clean_msg = first_error_msg.replace("Value error, ", "")
        
        return f"【參數驗證失敗】原因：{clean_msg}。請檢查您輸入的參數，並根據與使用者的對話重新調整後再試一次。"        
    return "【工具參數】驗證失敗，請檢查輸入格式重新嘗試"


def _tool_error_handler(error: ToolException) -> str:
    """
    當 Tool 內拋出 ToolException 時，會自動進入此函式。
    """
    raw_message = str(error)
    print(f"【ToolException 捕捉】原始錯誤訊息: {raw_message}")
    
    formatted_response = (
        "【工具執行異常】\n"
            "原因：目前查詢模組暫時無法回應（可能是維護中或連線逾期）。\n"
            "LLM 行動引導：請向使用者表達誠摯的歉意，說明目前系統正忙碌中，"
            "並主動詢問使用者『是否需要先幫您查詢其他功能』，"
            "或者請他們在 5 分鐘後重新嘗試。"
        )
    return formatted_response