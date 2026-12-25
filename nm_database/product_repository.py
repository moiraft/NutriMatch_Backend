from .mongo_client import get_collection
from .clean_vector import truncate_vectors
from nm_schemas import GetProductInput, QueryProductInput

from pymongo.errors import PyMongoError
import asyncio



# 精準匹配
async def get_product_by_IDorName(inputs:GetProductInput):
    """
    在 Product 的 collection 中,用 "_id"或 "name" 抓取明確指定的商品資料
    """
    try:
        query = {}
        conditions = []
        collection = await get_collection("Product")
        
        if inputs.id_list:
            conditions.append({"_id": {"$in": inputs.id_list}})
            
        if inputs.name:
            keywords = "|".join(inputs.name)
            conditions.append({"name":{"$regex": keywords, '$options': 'i'}})
            
        if conditions:
            query["$or"] = conditions
        else:
            return None
        
        pipeline = [
            { "$match": query },
            { "$project": { "image_url": 0, "metadata": 0 } },
            {'$limit': 5}
        ]
     
        print(f"get_product_by_IDorName -> 轉換後的 MongoDB Query: {pipeline}")
        cursor = collection.aggregate(pipeline)
        results = await cursor.to_list(length=None)
        
        if not results:
            print("找不到符合的產品")
            return None    
        return results
    
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【get_product_by_IDorName】發生錯誤") from e
        
        
# 模糊 
def indistinct_template(content, col, **other):
    template = {
        "text": {
            "query": content,
            "path": col,
        }
    }
    if other:
        template["text"].update(other)                
    return template

# 完全相等
def exact_template(content, col):
    template = {
        "equals": {
            "value": content,
            "path": col
        }
    }            
    return template


# 模糊匹配
async def query_product_by_condition(inputs: QueryProductInput) -> dict:
    """
    有明確的篩選範圍,查詢符合條件的商品
    """
    try:
        query = {}
        conditions = []           # 一般篩選條件（受 search_mode 的 ALL / ANY 控制）
        filter_conditions = []    # 硬性安全條件（一律必須完全符合，不影響算分）
        must_not_conditions = []  # 硬性排除條件（過敏原）
        
        result = {
            "is_recommended": False,
        }
        collection = await get_collection("Product")
        
        # ================= 1. 一般篩選條件 (conditions) =================
        if inputs.brand:
            conditions.append(indistinct_template(inputs.brand, "brand"))
            
        if inputs.ingredients:
            conditions.append(indistinct_template(inputs.ingredients, "ingredients"))
                
        if inputs.target_audiences:
            conditions.append(indistinct_template(inputs.target_audiences, "recommended_detail.target_audiences"))
                    
        if inputs.target_age_range or inputs.target_age:
            if inputs.target_age_range:
                conditions.append({
                    "range": {
                        "path": "recommended_detail.age_range.min",
                        "gte": inputs.target_age_range.min
                    }
                })
                conditions.append({
                    "range": {
                        "path": "recommended_detail.age_range.max",
                        "lte": inputs.target_age_range.max
                    }
                })
            else:
                conditions.append({
                    "range": {
                        "path": "recommended_detail.age_range.min",
                        "lte": inputs.target_age
                    }
                })
                conditions.append({
                    "range": {
                        "path": "recommended_detail.age_range.max",
                        "gte": inputs.target_age
                    }
                })

        # ================= 2. 硬性安全條件 (filter_conditions) =================
        if inputs.pregnancy_safe:
            filter_conditions.append(
                indistinct_template(inputs.pregnancy_safe, "safety_guardrails.pregnancy_safe")
            )
        
        if inputs.breastfeeding_safe:
            filter_conditions.append(
                indistinct_template(inputs.breastfeeding_safe, "safety_guardrails.breastfeeding_safe")
            )
        
        # 只有當使用者「需要避開警語 (True)」時，才強制要求商品的警語欄位為 False
        if inputs.anticoagulant_warning is True:
            filter_conditions.append(
                exact_template(False, "safety_guardrails.anticoagulant_warning")
            )
        
        if inputs.hypoglycemic_warning is True:
            filter_conditions.append(
                exact_template(False, "safety_guardrails.hypoglycemic_warning")
            )
            
        if inputs.antibiotic_interval is True:
            filter_conditions.append(
                exact_template(False, "safety_guardrails.antibiotic_interval")
            )
            
        if inputs.kidney_caution is True:
            filter_conditions.append(
                exact_template(False, "safety_guardrails.kidney_caution")
            )
        
        # ================= 3. 硬性排除條件 (mustNot) =================
        # 過敏原關鍵字 -> 不包含（在 Atlas Search 中，排除特定關鍵字必須用 mustNot，不能放進 filter）
        if inputs.allergens:
            must_not_conditions.append(
                indistinct_template(inputs.allergens, "safety_guardrails.allergens", synonyms="allergen_mapping")
            )
            
        # ================= 4. 組裝 compound query =================
        # 只要有任何一種條件存在就執行搜尋（避免只傳安全條件時被誤判為 not_found）
        if not (conditions or filter_conditions or must_not_conditions):
            result["status"] = "not_found"
            return result

        mode = inputs.search_mode
        if conditions:           
            if mode == "ALL":               
                query["must"] = conditions
            elif mode == "ANY":                
                query["should"] = conditions
                query["minimumShouldMatch"] = 1
        
        if filter_conditions:
            query["filter"] = filter_conditions
            
        if must_not_conditions:
            query["mustNot"] = must_not_conditions
        
        query_stage = {
            "$search": {
                "index": "product_keywords_index",
                "compound": query,
            }
        }
        
        # 建議改用 $addFields + $unset，避免部分 MongoDB 版本在 $project 混用 0 與新增欄位時報錯
        add_score_stage = {
            "$addFields": {
                "score": {"$meta": "searchScore"}
            }
        }
        unset_stage = {
            "$unset": ["image_url", "metadata"]
        }
        
        pipeline = [query_stage, add_score_stage, unset_stage]
        
        # 只有在有一般搜尋條件 (conditions) 時才過濾分數 >= 0.2
        # 因為純 filter / mustNot 查詢時，Atlas Search 給的基礎 score 可能是 0.0 或 1.0，加門檻可能誤殺結果
        if conditions:
            pipeline.append({"$match": {"score": {"$gte": 0.2}}})
            
        print(f"query_product_by_condition -> 轉換後的 MongoDB Query: {pipeline}")
        cursor = collection.aggregate(pipeline)
        results = await cursor.to_list(length=5)
        
        if not results:
            print("找不到符合的產品")
            return None    
        return results
        
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【query_product_by_condition】發生錯誤") from e



# 關鍵字 - 全文檢索
async def query_product_by_keywords(keyword:list):
    try:
        collection = await get_collection("Product")
        pipeline = [
          {
            "$search": {
              "index": "product_keywords_index",
              "text": {
                "query": keyword,
                "path": ["brand", "category", "consumption_timing", "description", "ingredients", "name", "precautions", "recommended", "safety_guardrails", "safety_guardrails.allergens", "usage"],
                "synonyms": "allergen_mapping"
              }
            }
          },
          { 
            "$project": {                
                "image_url": 0,
                "metadata": 0,
                "score": {"$meta": "searchScore"}
            }
          },
          {
              "$match": {"score": {"$gte": 0.2}}
          },
        ]
        
        print(f"query_product_by_keywords -> 轉換後的 MongoDB Query: {pipeline}")
        cursor = collection.aggregate(pipeline)
        results = await cursor.to_list(length=5)

        if not results:
            print(f"找不到符合 {keyword} 的產品")
            return None    
        return results
    
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【query_product_by_keywords】發生錯誤") from e

# 商品知識庫 - 向量檢索
async def vector_query_knowledge_base(vector_text:list):
    try:
        collection = await get_collection("Knowledge_base")        
        pipeline = [
          {
            "$vectorSearch": {
              "index": "knowledge_vector_index",
              "path": "embedding",
              "queryVector": vector_text,
              "numCandidates": 50,
              "limit": 5,
              "filter": {
                  "metadata.source_type": {"$in": ["brand_introduction", "product_blog"]} 
                  }
              }
          },
         {
             "$project": {
               "text": 1,
               "metadata": 1,
               "score": {"$meta": "vectorSearchScore"}
               }
             },
         {
             "$match": {"score": {"$gte": 0.2}}
         },
        ]
        
        clean_pipline = truncate_vectors(pipeline)
        print(f"vector_query_knowledge_base -> 轉換後的 MongoDB Query: {clean_pipline}")
        cursor = collection.aggregate(pipeline)
        results = await cursor.to_list(length=5)

        if not results:
            print("找不到符合的文章")
            return None    
        return results
    
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【vector_query_knowledge_base】發生錯誤") from e



async def test():
    # query = {"id_list": ["product_002", "vitabox_002"]}
    # re_name = re.escape('【孕婦專科】義大利第四代活性葉酸+甘胺酸亞鐵+天然蕎麥 B12')
    # tmp = GetProductInput(
    #     # _id = ["vitabox_003", "vitabox_008"],
    #     name= [re_name],
    #     user_raw_text="",
    #     hyde_template="",
    #     )
    query = QueryProductInput(
        ingredients= ["葉酸"],
        target_audiences= ["孕產族群"],
        pregnancy_safe= "safe",
        user_raw_text= "推薦適合孕婦吃的產品，成分為葉酸", 
        hyde_template= "依據台灣食品安全衛生管理法及健康食品管理法，禁止保健食品宣稱療效，應標示安全使用範圍，孕婦使用需特別注意成分安全性，避免誇大不實或醫療效能宣稱。"
        )
    # query = ["拿鐵"]
    return await query_product_by_condition(query)

if __name__ == "__main__":
    result = asyncio.run(test())
    print(result)
    if result:
        print(len(result))
        for i in result:
            print(i["_id"])
            print(i["safety_guardrails"]["allergens"])
            print("-"*15)
   