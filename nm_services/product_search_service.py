# -*- coding: utf-8 -*-
import config
from nm_schemas import GetProductInput, SearchProductsByDescriptionInput
from nm_database import query_product_by_keywords, vector_query_knowledge_base, get_product_by_IDorName

from langchain_openai import OpenAIEmbeddings
from pymongo.errors import PyMongoError


# 特定
def specificProduct_knowledge(query_product:list|None=None, query_vector:list|None=None) -> dict:
    try:
        result = {}
        vector_ouptput = _get_vector_text(query_vector)
        
        if vector_ouptput["status"] == "success":
            vector_text = vector_ouptput["data"]
        
        if query_product is None:
            query_product = "Not Found"
            result["product_list"] = None
        else:
            print(f"get_product_by_IDorName 搜尋到的商品，共 {len(query_product)} 筆")
            product_list = []
            for i in query_product:
                print(i["_id"])
                product_list.append(i["_id"])
            result["product_list"] = product_list
                
        res_text = (
            "#【商品資料庫查詢結果】n"
            "<product_data>\n"
            f"{query_product}\n"
            "</product_data>\n"
            )
        result["all_text"] = res_text + vector_text
    
        return result
    
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except RuntimeError as e:
        print(f"【內部函式錯誤】\n{str(e)}")
        raise RuntimeError("【內部函式】發生錯誤") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【specificProduct_knowledge】發生錯誤") from e


# 範圍篩選
def filterProducts_knowledge(query_product:list|None=None, query_vector:list|None=None) -> str:
    try:
        result = {}
        vector_ouptput = _get_vector_text(query_vector)
        
        if vector_ouptput["status"] == "success":
            vector_text = vector_ouptput["data"]
        
        if query_product is None:
            query_product = "Not Found"
            result["product_list"] = None
        else:
            print(f"query_product_by_condition 搜尋到的商品，共 {len(query_product)} 筆")
            product_list = []
            for i in query_product:
                print(i["_id"])
                product_list.append(i["_id"])
            result["product_list"] = product_list
            
        res_text = (
            "#【商品資料庫查詢結果】n"
            "<product_data>\n"
            f"{query_product}\n"
            "</product_data>\n"
            )
        result["all_text"] = res_text + vector_text
    
        return result

    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except RuntimeError as e:
        print(f"【內部函式錯誤】\n{str(e)}")
        raise RuntimeError("【內部函式】發生錯誤") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【filterProducts_knowledge】發生錯誤") from e


def calculate_rrf(keyword_results, vector_results, k_constant=60, top_n=5):
    """
    使用 RRF 演算法融合關鍵字檢索與向量檢索的結果。
    
    :param keyword_results: 關鍵字檢索結果，格式為 [{"id": "商品ID", "score": 分數}, ...]，已按分數降序排序
    :param vector_results: 向量檢索結果，格式同上，已按相似度降序排序
    :param k_constant: RRF 常數，標準文獻推薦為 60
    :param top_n: 最終想要推薦的商品數量
    :return: 融合排序後的商品 ID 列表
    """
    rrf_scores = {}

    # 1. 處理關鍵字檢索排名 (排名從 1 開始)
    for rank, item in enumerate(keyword_results, start=1):
        item_id = item["_id"]
        # 計算當前排名的 RRF 分數
        score = 1.0 / (k_constant + rank)
        # 存入字典中
        rrf_scores[item_id] = rrf_scores.get(item_id, 0.0) + score

    # 2. 處理向量檢索排名 (排名從 1 開始)
    for rank, item in enumerate(vector_results, start=1):
        item_id = item["_id"]
                    
        score = 1.0 / (k_constant + rank)
        # 如果關鍵字階段已經有該商品，會直接「累加」分數；若無則新增。這自然實現了去重與雙路加權
        rrf_scores[item_id] = rrf_scores.get(item_id, 0.0) + score

    # 3. 根據 RRF 總分由高到低進行最終排序
    # sorted_items 格式為 [('商品ID', 總分), ...]
    sorted_items = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)

    # 4. 僅取出前 N 個商品的 ID
    final_recommendations = [item_id for item_id, score in sorted_items[:top_n]]
    return final_recommendations

# 模糊商品描述
async def productsByDescription_knowledge(inputs:SearchProductsByDescriptionInput) -> str:
    try:
        result = {}
        vector_to_product = False
        
        query_product, vector_product = None, None
        embeddings = OpenAIEmbeddings(api_key=config.OPENAI_API_KEY)
        if inputs.search_keywords:
            print("正在搜尋商品資料")
            query_product = await query_product_by_keywords(inputs.search_keywords)
        
        if inputs.user_raw_text:
            raw_vector = embeddings.embed_query(inputs.user_raw_text)            
            print("正在搜尋商品向量資料")
            query_vector = await vector_query_knowledge_base(raw_vector)
        
        vector_ouptput = _get_vector_text(query_vector)


        if query_product is not None:
            print(f"query_product_by_keywords 搜尋到的商品，共 {len(query_product)} 筆")
            keyword_list = []
            for i in query_product:
                tmp = {}                
                print(i["_id"])
                tmp["_id"] = i["_id"]
                tmp["score"] = i["score"]
                keyword_list.append(tmp)
                
        if vector_ouptput["status"] == "success":
            vector_text = vector_ouptput["data"]
            if vector_ouptput["is_recommended"]:
                vector_to_product = True
                
                vector_list = vector_ouptput["product_list"]                
                all_list = calculate_rrf(keyword_list, vector_list)
                keyword_ids = {item["_id"] for item in keyword_list}
                vector_ids = {item["_id"] for item in vector_list}
                vector_ids_pure = vector_ids - keyword_ids
                vector_only_contributed_ids = [pid for pid in all_list if pid in vector_ids_pure]
                
                
                to_query = GetProductInput(id_list = vector_only_contributed_ids, user_raw_text = "", hyde_template = "")
                if vector_to_product:
                    print("正在將向量資料提及的商品轉成商品資料")
                    vector_product = await get_product_by_IDorName(to_query)
                
        if vector_product is not None:
            print(f"get_product_by_IDorName 搜尋到的商品，共 {len(vector_product)} 筆")
            for i in vector_product:
                print(i["_id"])
        
        
        keyword_product = []
        for k in query_product:
            if k["_id"] in keyword_ids:
                keyword_product.append(k)
                
        five_product = keyword_product + vector_product
        if five_product is None:
            five_product = "Not Found"
            result["product_list"] = None
        else:
            print(f"最終商品，共 {len(five_product)} 筆")
            product_list = []
            for i in five_product:
                print(i["_id"])
                product_list.append(i["_id"])
            result["product_list"] = product_list
            
        res_text = (            
            "#【商品資料庫查詢結果】\n"
            "<product_data>\n"
            f"{five_product}\n"
            "</product_data>\n"
            )
        result["all_text"] = res_text + vector_text
    
        return result

    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except RuntimeError as e:
        print(f"【內部函式錯誤】\n{str(e)}")
        raise RuntimeError("【內部函式】發生錯誤") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【productsByDescription_knowledge】發生錯誤") from e


def _get_vector_text(query_vector: list | None = None) -> dict:
    try:
        result = {"is_recommended": False}
        warnings_text = "- 目前無特殊用藥背景提醒。"

        # 同時防呆 None 與空串列 []
        if not query_vector:
            print("【向量資料庫查無結果！】")
            query_vector_text = "Not Found"
        else:
            print(f"【向量資料庫查詢結果】 共 {len(query_vector)} 筆")
            clear_query = []
            product_id = []
            warnings = []  # 移出迴圈外，避免被下一筆資料覆蓋

            for i in query_vector:
                doc_id = i.get("_id", "N/A")
                score = i.get("score", 0)
                print(f"_id：{doc_id}, score：{score}")

                article_metadata = i.get("metadata", {})
                source_info = article_metadata.get("source", {})

                tmp = {
                    "text": i.get("text", ""),
                    "source_title": source_info.get("title", "未知來源"),
                    "source_url": source_info.get("url", ""),
                }
                clear_query.append(tmp)

                article_flags = article_metadata.get("safety_flags") or {}
                # 1. 文章提及：抗凝血劑交互作用
                if article_flags.get("anticoagulant_interaction") is True:
                    warnings.append("- ⚠️【用藥注意】此主文獻有提及『抗凝血劑的交互作用/增加出血風險』。請務必在回答中額外提醒使用者，若有服用抗凝血劑、薄血藥或阿斯匹靈，食用前應特別注意並諮詢醫師。")

                # 2. 文章提及：降血糖藥交互作用
                if article_flags.get("hypoglycemic_interaction") is True:
                    warnings.append("- ⚠️【用藥注意】此主文獻有提及『降血糖藥的交互作用』。請在回答中額外提醒，若有服用降血糖藥或糖尿病患者，食用時需注意血糖控制與低血糖風險。")

                # 3. 文章提及：需與抗生素間隔
                if article_flags.get("antibiotic_interval_needed") is True:
                    warnings.append("- ⏳【食用時機】此主文獻有提及『需與抗生素間隔食用』。請在回答中提醒，若正在服用抗生素，建議間隔 1~2 小時食用以確保效果。")

                # 4. 文章提及：腎臟病注意事項
                if article_flags.get("kidney_disease_caution") is True:
                    warnings.append("- ⚠️【疾病注意】此主文獻有提及『腎臟病食用注意事項』。請在回答中提醒腎臟病患者食用前需特別注意（限制高鈉、高蛋白或高鉀產品）。")

                # 5. 文章提及：痛風/高尿酸注意事項
                if article_flags.get("gout_uric_acid_caution") is True:
                    warnings.append("- ⚠️【疾病注意】此主文獻有提及『痛風/高尿酸食用注意事項』。請在回答中提醒，此成分可能含高嘌呤/普林，痛風患者需留意。")

                # 6. 文章提及：懷孕期應避免 (avoid)
                if article_flags.get("pregnancy_risk") == "avoid":
                    warnings.append("- ❌【食用禁忌】此主文獻明確提及孕婦『應避免食用/禁忌』。若提及孕婦相關話題，請嚴格警告不可食用。")
                elif article_flags.get("pregnancy_risk") == "consult_doctor":
                    warnings.append("- 👨‍⚕️【溫馨提示】此主文獻提及孕婦『食用前需諮詢醫師』。請在適當時機提醒。")

                # 7. 文章提及：哺乳期應避免 (avoid)
                if article_flags.get("breastfeeding_risk") == "avoid":
                    warnings.append("- ❌【食用禁忌】此主文獻明確提及哺乳期『應避免食用/有退奶風險』。請務必予以提醒。")
                elif article_flags.get("breastfeeding_risk") == "consult_doctor":
                    warnings.append("- 👨‍⚕️【溫馨提示】此主文獻提及哺乳期『食用前需諮詢醫師』。請在適當時機提醒。")

                # 8. 文章提及：年齡限制
                age_limit = article_flags.get("age_limit_warning")
                if age_limit == "infants_forbidden":
                    warnings.append("- 🚫【年齡限制】此主文獻有提及『嬰幼兒禁用/不宜食用』，請在回答中明確提示此限制。")
                elif age_limit == "under_15_forbidden":
                    warnings.append("- 🚫【年齡限制】此主文獻有提及『15 歲以下不宜食用』，請在回答中明確提示此限制。")

                # 9. 文章提及：含有過敏原
                article_allergens = article_flags.get("allergens_mentioned") or []
                if article_allergens:
                    allergens_str = ", ".join(article_allergens)
                    warnings.append(f"- 🥛【過敏原提示】此主文獻明確提及包含過敏原成分：『{allergens_str}』。請在回答末尾順口提醒使用者注意。")

                # 安全讀取 product_id（政府文獻通常沒有此欄位）
                prod_ids = article_metadata.get("product_id")
                if prod_ids:
                    for j in prod_ids:
                        product_id.append({"_id": j, "score": score})

            query_vector_text = clear_query
            unique_data = {}
            for item in product_id:
                item_id = item["_id"]
                if item_id not in unique_data or item["score"] > unique_data[item_id]["score"]:
                    unique_data[item_id] = item

            top_10 = sorted(unique_data.values(), key=lambda item: item["score"], reverse=True)[:10]
            if top_10:
                result["is_recommended"] = True
                result["product_list"] = top_10

            if warnings:
                # 使用 dict.fromkeys 去除重複的警語並保留順序
                unique_warnings = list(dict.fromkeys(warnings))
                warnings_text = "\n".join(unique_warnings)

        res_text = (
            "#【商品知識庫查詢結果】\n"
            "<vector_knowledge_base>\n"
            f"{query_vector_text}\n"
            "【特別安全提醒】\n"
            f"{warnings_text}\n"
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
        raise RuntimeError("【_get_vector_text】發生錯誤") from e


if __name__ == "__main__":
    # sp = GetProductInput(
    #     _id =["product_001","vitabox_006"],
    #     user_raw_text = "最近有點消化不好",
    #     hyde_template = ""
    #     )
    
    # qp = QueryProductInput(
    #     target_age = 3,
    #     user_raw_text = "有對3歲小孩身體健康有幫助的營養品嗎",
    #     hyde_template = "",
    #     )
        
    sdp = SearchProductsByDescriptionInput(
        search_keywords = ['薑黃'],
        user_raw_text = "孕婦可以吃薑黃嗎?",
        hyde_template = "",
        )
        
    # result = productsByDescription_knowledge(sdp)
    print(result)