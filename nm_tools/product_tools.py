import config
from nm_schemas import GetProductInput, QueryProductInput, SearchProductsByDescriptionInput
from nm_services import specificProduct_knowledge, filterProducts_knowledge, productsByDescription_knowledge, get_regulatory_text
from .nm_tool_error_handler import _params_validation_handler, _tool_error_handler
from nm_prompt import answer_str
from nm_database import (
    get_product_by_IDorName, query_product_by_condition, 
    query_product_by_keywords, vector_query_knowledge_base,
    get_regulatory_monographs, vector_query_check_regulatory,
)

from langchain_core.tools import tool, ToolException
from langchain_openai import OpenAIEmbeddings
from functools import wraps
from typing import Type
from pydantic import BaseModel




def with_error_handlers(tool_obj):
    tool_obj.handle_tool_error = _tool_error_handler
    tool_obj.handle_validation_error = _params_validation_handler
    return tool_obj


def pydantic_tool(schema_cls: Type[BaseModel]):
    """結合 LangChain @tool 與自動打包 Pydantic Class 的裝飾器"""
    def decorator(func):
        @wraps(func)
        async def wrapper(**kwargs):
            # 自動將 LLM 傳入的平鋪參數，打包成你的 Pydantic 物件
            params = schema_cls(**kwargs)
            return await func(params)
        
        # 交給 LangChain 包裝成 Tool，並指定扁平化的 args_schema 給 LLM 看
        return tool(args_schema=schema_cls)(wrapper)
    return decorator


@with_error_handlers
@pydantic_tool(GetProductInput)
async def get_specific_product(params: GetProductInput) -> dict:
    """
    【單一特定商品詳情查詢工具】
    當且僅當使用者明確指定『完整的特定商品名稱』或『商品 ID』時使用，用於精準獲取該單一商品的詳細規格、成分與注意事項。
    
    【適用範例】：
    - 「幫我查一下『仲安家夜安飲Plus』這款產品」
    - 「指定詢問的商品ID：product_001 」
    
    【禁止使用與路由轉向】：
    1. 若使用者沒有提及具體的商品全名或編號，**絕對禁止**使用此工具。
    2. 若使用者僅提及「品牌名稱」（如：有沒有賣 Vitabox 的產品）或「成分/功能」（如：想找葉黃素），請改用 `search_filter_products` 或 `search_products_by_description`。
    """
    try:
        result ={}
        result_text = answer_str + f"請以下面的資料,回答使用者問題 {params.user_raw_text}"
        
        #查詢資料庫
        query_product, query_vector = None, None
        embeddings = OpenAIEmbeddings(api_key=config.OPENAI_API_KEY)
        if params:
            print("正在搜尋商品資料")
            query_product = await get_product_by_IDorName(params)
        
        if params.user_raw_text:
            raw_vector = embeddings.embed_query(params.user_raw_text)            
            print("正在搜尋商品向量資料")
            query_vector = await vector_query_knowledge_base(raw_vector)
        
        product_output = specificProduct_knowledge(query_product, query_vector)
       
        result_text += product_output.get("all_text", "")
        
        #法規
        product_list = product_output.get("product_list") or []
        if product_list:
            regu_params = {"products": product_list}
        else:
            regu_params = None
        hyde_text = params.hyde_template
        
        #查詢資料庫
        hyde_vector = embeddings.embed_query(hyde_text)
        vector_requ = await vector_query_check_regulatory(hyde_vector)
        if regu_params:
            object_requ = await get_regulatory_monographs(regu_params)
        else:
            object_requ = None
            
        requ_output = get_regulatory_text(vector_requ, object_requ)
        
        if requ_output["status"] == "success":
            result_text += requ_output["data"]
            
        result["llm_output"] = result_text
        result["frontend_output"] = product_list
            
        return result
    
    except Exception as e:
        raise ToolException(str(e))
        

    
@with_error_handlers  
@pydantic_tool(QueryProductInput)
async def search_filter_products(params: QueryProductInput) -> dict:
    """
    【結構化欄位精準篩選工具】
    當使用者明確指定「可對應資料庫欄位的硬性規格、成分或安全限制」時使用。此工具會嚴格比對結構化欄位（如：年齡數字、孕婦適用性、特定成分名稱）。
    
    【適用情境】：使用者直接說出明確條件。
    - 範例 1：「有沒有適合 50 歲的保健品」（明確年齡數字）
    - 範例 2：「推薦不含葉酸且孕婦可以吃的品牌」（明確安全限制與成分排除）
    - 範例 3：「找含有薑黃成分的產品」（明確成分名稱）
    
    【禁止使用與路由轉向】：
    1. 若使用者描述的是「主觀感受、身體症狀、日常情境」（如：經常加班很累、眼睛酸），**絕對禁止**調用此工具，請改用 `search_products_by_description`。
    2. 若使用者僅說「長輩、小孩」等模糊年齡層（未給具體數字），請改用 `search_products_by_description`。
    3. 【混合情境優先級】：若使用者「同時」提出安全限制（如孕婦、素食）與身體症狀（如眼睛酸），請**優先調用 `search_products_by_description`** 找尋對應症狀的商品，再依據工具回傳的安全標示進行過濾回答。
    
    【參數擷取原則】：僅擷取使用者原話中明確出現的條件填入，嚴禁自行腦補或推理未提及的限制。
    """
    try:
        result ={}
        result_text = answer_str + f"請以下面的資料,回答使用者問題 {params.user_raw_text}"
        
        #查詢資料庫
        query_product, query_vector = None, None
        embeddings = OpenAIEmbeddings(api_key=config.OPENAI_API_KEY)
        if params:
            print("正在搜尋商品資料")
            query_product = await query_product_by_condition(params)
        
        if params.user_raw_text:
            raw_vector = embeddings.embed_query(params.user_raw_text)            
            print("正在搜尋商品向量資料")
            query_vector = await vector_query_knowledge_base(raw_vector)
        
        product_output = filterProducts_knowledge(query_product, query_vector)
        
        result_text += product_output.get("all_text", "")
        
        #法規
        product_list = product_output.get("product_list") or []
        if product_list:
            regu_params = {"products": product_list}
        else:
            regu_params = None
        hyde_text = params.hyde_template
        
        #查詢資料庫
        hyde_vector = embeddings.embed_query(hyde_text)
        vector_requ = await vector_query_check_regulatory(hyde_vector)
        if regu_params:
            object_requ = await get_regulatory_monographs(regu_params)
        else:
            object_requ = None
            
        requ_output = get_regulatory_text(vector_requ, object_requ)
        
        if requ_output["status"] == "success":
            result_text += requ_output["data"]
        
        result["llm_output"] = result_text
        result["frontend_output"] = product_list
        
        return result
    
    except Exception as e:
        raise ToolException(str(e))
        

@with_error_handlers    
@pydantic_tool(SearchProductsByDescriptionInput)
async def search_products_by_description(params: SearchProductsByDescriptionInput) -> dict:
    """
    【情境、症狀與模糊需求檢索工具】
    當使用者使用「日常情境、身體困擾、不適症狀、劑型偏好或模糊對象」等無法直接對應資料庫結構化欄位的描述時使用。此工具會結合全文檢索與語意向量，比對商品的描述、功效與注意事項。
    
    【適用情境】：使用者表達具體生活情境、不適部位或模糊對象。
    - 範例 1：「最近經常熬夜加班身體很虛」
    - 範例 2：「看螢幕太久眼睛很酸」
    - 範例 3：「有沒有長輩吞得下去的補品」
    
    【⚠️ 嚴禁調用（重度模糊攔截）】：
    若使用者僅說「我想補身體」、「有推薦的嗎」、「哪款比較好」等**完全無具體症狀、情境或對象**的空泛語句，**絕對禁止調用此工具**，請直接依照系統原則向使用者禮貌追問。
    
    【核心任務】：扮演專業健康顧問，將使用者的情境或症狀「轉譯」為 1~3 個最適合資料庫檢索的「核心關鍵字（Search Queries）」（修正原本「核心核心」的錯字）。
    【轉譯範例】：
    - 輸入：「經常熬夜加班很累」 -> 轉譯關鍵字：['抗疲勞', 'B群', '蜆精']
    - 輸入：「追劇眼睛酸」 -> 轉譯關鍵字：['眼睛乾澀', '葉黃素', '護眼']
    - 輸入：「長輩吞不下去」 -> 轉譯關鍵字：['液態', '滴雞精', '好吞嚥']
    """
    try:
        result ={}
        result_text = answer_str + f"請以下面的資料,回答使用者問題 {params.user_raw_text}"
        
        product_output =  await productsByDescription_knowledge(params)
        result_text += product_output.get("all_text", "")
        
        #法規
        product_list = product_output.get("product_list") or []
        if product_list:
            regu_params = {"products": product_list}
        else:
            regu_params = None
        hyde_text = params.hyde_template
        
        #查詢資料庫
        embeddings = OpenAIEmbeddings(api_key=config.OPENAI_API_KEY)
        hyde_vector = embeddings.embed_query(hyde_text)
        vector_requ = await vector_query_check_regulatory(hyde_vector)
        if regu_params:
            object_requ = await get_regulatory_monographs(regu_params)
        else:
            object_requ = None
            
        requ_output = get_regulatory_text(vector_requ, object_requ)
        
        
        if requ_output["status"] == "success":
            result_text += requ_output["data"]  
            
        result["llm_output"] = result_text
        result["frontend_output"] = product_list
            
        return result
    
    except Exception as e:
        raise ToolException(str(e))
    

product_tools = [
    get_specific_product,
    search_filter_products,
    search_products_by_description
    ]
