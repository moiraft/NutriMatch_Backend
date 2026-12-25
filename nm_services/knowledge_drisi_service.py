# -*- coding: utf-8 -*-
from nm_schemas import CombinedDRIsInput, DRIsProfileInput, DRIsNutrientInput

from pymongo.errors import PyMongoError



def seach_DRIs_information(inputs:CombinedDRIsInput, query_profile:list|None=None, query_nutrient:list|None=None, query_vector:list|None=None) -> dict:
    try:
        result = {}
        
        if query_profile is None and query_nutrient is None and query_vector is None:
            result["status"] = "not_found"
            return result
            
        if inputs.search_mode in {"nutrient_only", "nutrient_knowledge"}:
            if inputs.use_nutrient.demographic:
                final_nutrients = []
                demographic = inputs.use_nutrient.demographic
                for item in query_nutrient:
                    filtered_matrix = []
                    
                    for dgp in item["dri_demographic_matrix"]:
                        is_match = True
                        
                        if demographic.demographic_tag and demographic.demographic_tag != dgp.get("demographic_tag"):
                            is_match = False                            
                      
                        if is_match and demographic.gender:
                            # 如果資料寫 both 代表男女皆可；如果不等於 both 且與使用者性別不同，則不符
                            if dgp.get("gender") != "both" and dgp.get("gender") != demographic.gender:
                                is_match = False
                                
                        if is_match and demographic.age:
                            age_range = dgp.get("age_range", {})
                            age_min = age_range.get("min", 0)
                            age_max = age_range.get("max", float('inf'))
                            if not (age_min <= demographic.age <= age_max):
                                is_match = False
        
                        if is_match:
                            filtered_matrix.append(dgp)
                    

                    if filtered_matrix:
                        matched_item = item.copy() 
                        matched_item["dri_demographic_matrix"] = filtered_matrix
                        final_nutrients.append(matched_item)
                        
                query_nutrient = final_nutrients
        
        clean_vector = []
        if query_vector is not None:
            for doc in query_vector:
                tmp = {}
                tmp["text"] = doc["text"]
                tmp["source"] = {
                    "title": doc["metadata"]["source"]["part_title"],
                    "version": doc["metadata"]["source"]["version"],
                    "url": doc["metadata"]["source"]["url"],
                    }
                clean_vector.append(tmp)
            query_vector = clean_vector
        else:
            query_vector = "Not Found"
        
        if query_profile is None:
            query_profile = "Not Found"
        if query_nutrient is None:
            query_nutrient = "Not Found"
            
        res_text = (
            "[系統嚴格指令：以下為工具回傳之唯一合法資料來源。LLM 在回答問題時，必須 100% 基於此工具回傳的文字內容，嚴禁自行補充、推測或調用外部常識。若以下內容無法回答使用者，請直接回覆「查無資料」。]\n"
            "#【國人膳食營養素參考攝取量 (DRIs) 資料庫查詢結果】\n"
            "<profile_oriented_data>\n"
            f"{query_profile}\n"
            "</profile_oriented_data>\n"
            "<nutrient_oriented_data>\n"
            f"{query_nutrient}\n"
            "</nutrient_oriented_data>\n"
            "<vector_knowledge_base>\n"
            f"{query_vector}\n"
            "</vector_knowledge_base>\n"
            )
        
        result["status"] = "success"
        result["data"] = res_text
        return result      
    
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except RuntimeError as e:
        print(f"【內部函式錯誤】\n{str(e)}")
        raise RuntimeError("【內部函式】發生錯誤") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【seach_DRIs_information】發生錯誤") from e
        
if __name__ == "__main__":
    pro = DRIsProfileInput(
        profile_name =["兒童 - 幼兒期 (1-3歲)"],
        )
    
    nu = DRIsNutrientInput(
        nutrient_name = ["葉酸 (Folate / Vitamin B9)"],
        # demographic = {"demographic_tag":"兒童"}
        )
    input_test = CombinedDRIsInput(
           search_mode="nutrient_only",
           # use_profile=pro,
           use_nutrient=nu,
           hyde_template="",
           user_raw_text=""
           )
    result = seach_DRIs_information(input_test)
    print(result["status"])
    if result["status"] == "success":
        print(result["data"])
