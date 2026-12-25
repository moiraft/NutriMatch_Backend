import config
from nm_schemas import SearchNCBInput, CombinedDRIsInput, QueryProductInput, GetProductInput
from nm_services import search_pubmed_abstracts, get_regulatory_text, seach_DRIs_information
from .nm_tool_error_handler import _params_validation_handler, _tool_error_handler
from nm_prompt import answer_str
from nm_database import (
    get_definition_science, get_safety_contraindication,
    query_DRIsInfo_by_profile, query_DRIsInfo_by_nutrient, vector_query_DRIs_information,
    get_regulatory_monographs, vector_query_check_regulatory,
    query_product_by_condition, get_product_by_IDorName
)

from langchain_core.tools import tool, ToolException
from langchain_openai import OpenAIEmbeddings
from functools import wraps
from typing import Type
from pydantic import BaseModel
import re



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
@pydantic_tool(SearchNCBInput)
async def search_ncbi_literature(params: SearchNCBInput) -> dict:
    """
    【PubMed 醫學文獻與科學實證檢索工具】
    搜尋 PubMed 醫學文獻資料庫，獲取保健食品或特定營養素在醫學、生理機制與臨床研究上的最新結構化標題與摘要。
    
    【適用情境】：
    - 使用者詢問特定成分的「科學證據、生理機轉、臨床實驗結果」或「懷疑某成分的實際功效」（例如：「有沒有臨床研究證明葉黃素對黃斑部病變有效？」、「吃膠原蛋白真的有效嗎？」）。
    
    【與商品檢索的邊界（重要）】：
    1. 若使用者單純詢問「最近眼睛酸，推薦什麼保健品？」（求商品推薦，未質疑科學功效），請**不要**調用此工具，直接調用 `search_products_by_description`。
    2. 若使用者同時包含「功效疑問＋商品需求」（例如：「吃葉黃素對眼睛酸真的有效嗎？順便推薦我幾款」），請**同時調用** `search_ncbi_literature` 與 `search_products_by_description`。
    """
    try:
        result = {}
        result_text = answer_str + f"請以下面的資料,回答使用者問題 {params.user_raw_text}"
        
        # 查詢資料庫
        query_ingredient, query_symptom, rec_product_list = None, None, []
        if params.ingredient:
            print(f"正在資料庫，搜尋與 {params.ingredient} 相關的醫學名詞...")
            query_ingredient = await get_definition_science(params.ingredient)
            # 營養素 - 推薦商品搜尋 
            if query_ingredient:              
                ing = query_ingredient[0].get("search_keywords", None)                 
                if ing:
                    product_input = QueryProductInput(
                        ingredients = ing,
                        user_raw_text = "",
                        hyde_template = ""
                        )
                    query_product = await query_product_by_condition(product_input)                  
                    if query_product:                        
                        for i in query_product:
                            print(i["_id"])
                            rec_product_list.append(i["_id"])                
                
        if params.symptom:
            print(f"正在資料庫，搜尋與 {params.symptom} 相關的醫學名詞...")
            query_symptom = await get_safety_contraindication(params.symptom)
        
        ncbi_output = search_pubmed_abstracts(params, query_ingredient, query_symptom)
        
        # 查詢結果
        if ncbi_output["status"] == "not_found":
            ncbi_text = "【查詢結果】未查詢到任何相關的 PubMed 醫學文獻的標題與摘要。"
        elif ncbi_output["status"] == "success":
            ncbi_text = ncbi_output["data"]
        result_text += ncbi_text            
            
        # 法規
        if params.ingredient:
            regu_ing = [item.strip() for item in params.ingredient.split(",") if item.strip()]           
        else:
            regu_ing = ""
            
        if ncbi_output.get("requ"):
            requ_health = list(ncbi_output["requ"])
        else:
            requ_health = []
        
        if regu_ing or requ_health:
            regu_params = {
                "health": requ_health,
                "ingredients": regu_ing 
                }
        else:
            regu_params = {}
        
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
        
        if requ_output["status"] == "not_found":
            regu_text = None
        elif requ_output["status"] == "success":
            regu_text = requ_output["data"]
            result_text += regu_text
        
        result["llm_output"] = result_text
        result["frontend_output"] = rec_product_list
        
        return result
    
    except Exception as e:
        raise ToolException(str(e))


@with_error_handlers    
@pydantic_tool(CombinedDRIsInput)
async def search_dietary_guidelines(params: CombinedDRIsInput) -> dict:
    """
    【國人膳食營養素參考攝取量 (DRIs) 第八版查詢工具】
    當使用者詢問特定族群（如孕婦、幼兒、長輩）或特定營養素的「每日建議攝取量 (RDA/AI)」、「上限攝取量 (UL)」、「一天該吃多少劑量」，或詢問 DRIs 專有名詞定義時使用。
    
    資料庫整合三種來源：
    1. 族群導向結構化資料：查詢特定族群適用的多種營養素參考攝取量。
    2. 營養素導向結構化資料：查詢特定營養素在不同族群的數值或進行跨族群比較。
    3. DRIs 向量知識庫：檢索定義、概念（如 RDA, AI, UL）、官方說明與背景知識（不可用此處的文字片段取代結構化正式數值）。
    
    【search_mode 模式選擇原則】：
    - 僅查族群的多種營養素數值：選 "profile_only"，且必須填寫 `use_profile`。
    - 僅查特定營養素跨族群數值或比較：選 "nutrient_only"，且必須填寫 `use_nutrient`。
    - 僅解釋 DRIs 概念、定義或原則：選 "knowledge_only"，不需填寫 `use_profile` 與 `use_nutrient`。
    - 需要族群數值＋背景知識解釋：選 "profile_knowledge"，且必須填寫 `use_profile`。
    - 需要營養素數值＋背景知識解釋：選 "nutrient_knowledge"，且必須填寫 `use_nutrient`。
    
    【🚨 複數條件衝突仲裁規則（重要）】：
    - 當提問同時提到「兩種（含）以上的營養素」且「對應同一個特定族群」時（例如：詢問孕婦吃鈣和鐵的量）：
      必須優先切換為族群導向模式，選擇 "profile_only"（或 "profile_knowledge"），並填寫 `use_profile`。
      絕對不可選擇 nutrient 相關模式，因為該模式一次只能查詢一種營養素。
    """
    try:
        result ={}
        result_text = answer_str + f"請以下面的資料,回答使用者問題 {params.user_raw_text}"
        
        #查詢資料庫
        query_profile, query_nutrient, query_vector = None, None, None
        embeddings = OpenAIEmbeddings(api_key=config.OPENAI_API_KEY)
        if params.use_profile:
            print("正在搜尋 DRIs 族群導向資料")
            query_profile = await query_DRIsInfo_by_profile(params.use_profile)
        if params.use_nutrient:
            print("正在搜尋 DRIs 營養素導向資料")
            query_nutrient = await query_DRIsInfo_by_nutrient(params.use_nutrient)
        if params.user_raw_text:
            raw_vector = embeddings.embed_query(params.user_raw_text)                
            print("正在搜尋 DRIs 向量資料")
            query_vector = await vector_query_DRIs_information(raw_vector)
        
        dris_output =  seach_DRIs_information(params, query_profile, query_nutrient, query_vector)
        
        # 法規 ＆ 推薦商品，目前兩筆資料只會查詢一個
        product_list, requ_list = [], []
        if query_profile or query_nutrient:
            tmp = set()
            if query_profile:                
                for i in query_profile:
                    tmp.update(i["applicable_product_tags"])
                tmp = list(tmp)
                if tmp:
                    product_input = QueryProductInput(
                        target_audiences = tmp,
                        user_raw_text = "",
                        hyde_template = ""
                        )
                    rec_product = await query_product_by_condition(product_input)
            elif query_nutrient:
                regu_ing = set()
                for i in query_nutrient:
                    for j in i["product_association"]:
                        product_name = re.escape(j)
                        print(product_name)
                        tmp.add(product_name)
                    regu_ing.add(i["nutrient_name"].split("(")[0].strip())
                tmp = list(tmp)
                if tmp:
                    product_input = GetProductInput(
                        name = tmp,
                        user_raw_text = "",
                        hyde_template = ""
                        )
                    rec_product = await get_product_by_IDorName(product_input)              
                if regu_ing:
                    requ_list = list(regu_ing)    
           
            for i in rec_product:
                print(i["_id"])
                product_list.append(i["_id"])
        
        # 查詢結果
        if dris_output["status"] == "not_found":
            dris_text = "【查詢結果】未查詢到任何與國人膳食攝取量或商品相關的資訊。"
        elif dris_output["status"] == "success":
            dris_text = dris_output["data"]
        result_text += dris_text        
            
        regu_params = {"ingredients": requ_list}                       
        hyde_text = params.hyde_template
        
        #查詢資料庫
        hyde_vector = embeddings.embed_query(hyde_text)
        vector_requ = await vector_query_check_regulatory(hyde_vector)
        if regu_params:
            object_requ = await get_regulatory_monographs(regu_params)
        else:
            object_requ = None
        
        requ_output = get_regulatory_text(vector_requ, object_requ)
        if requ_output["status"] == "not_found":
            regu_text = None
        elif requ_output["status"] == "success":
            regu_text = requ_output["data"]
            result_text += regu_text
            
        result["llm_output"] = result_text
        result["frontend_output"] = product_list
         
        return result
    
    except Exception as e:
        raise ToolException(str(e))
    

knowledge_tools = [
    search_ncbi_literature,
    search_dietary_guidelines
    ]