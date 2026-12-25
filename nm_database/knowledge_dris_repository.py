# -*- coding: utf-8 -*-
from .mongo_client import get_collection
from .clean_vector import truncate_vectors
from nm_schemas import DRIsProfileInput, DRIsNutrientInput

from pymongo.errors import PyMongoError
import asyncio


# 結構 - 客群
async def query_DRIsInfo_by_profile(inputs:DRIsProfileInput):
    """
    人群：profile_name、gender、applicable_product_tags、age_range
    """
    try:
        query = {'_id': {"$regex": r"^profile_\d{2}$"}}
        collection = await get_collection("DRIs_information")
        
        if inputs.profile_name:
            query.update({"profile_name": {"$in":inputs.profile_name}})
        else:
            # $and                  
            if inputs.applicable_product_tags:
                query.update({"applicable_product_tags": {"$in":inputs.applicable_product_tags}})

            if inputs.gender:
                query.update({"demographics.gender": inputs.gender})             
    
            if inputs.age:
                query.update({"demographics.age_range.min": {"$lte": inputs.gender}})
                query.update({"demographics.age_range.max": {"$gte": inputs.gender}})
                
        print(f"query_DRIsInfo_by_profile -> 轉換後的 MongoDB Query: {query}")
        cursor = collection.find(
                query,
                {"metadata": 0}
                )
        result =  await cursor.to_list(length=5)
        
        if result:
            return result
        else:
            print("DRIs-族群搜尋，找不到相關的資料")
            return None
    
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【query_DRIsInfo_by_profile】發生錯誤") from e
    

# 結構 - 營養成分
async def query_DRIsInfo_by_nutrient(inputs:DRIsNutrientInput):
    """
    營養成分
    """
    try:
        query = {'_id': {"$regex": r"^dri_nutrient_\d{2}$"}}
        conditions = []
        collection = await get_collection("DRIs_information")
        
        # $or
        if inputs.nutrient_id:
            conditions.append({"nutrient_id": {"$in":inputs.nutrient_id}})
            
        if inputs.nutrient_name:
            conditions.append({"nutrient_name": {"$in":inputs.nutrient_name}})
            
        if inputs.category:
            conditions.append({"category": inputs.category})
            
        query["$or"] = conditions
        print(f"query_DRIsInfo_by_nutrient -> 轉換後的 MongoDB Query: {query}")
        cursor = collection.find(
                query,
                {"metadata": 0}
                )
        result =  await cursor.to_list(length=5)
        
        if result:
            return result
        else:
            print("DRIs-族群搜尋，找不到相關的資料")
            return None
    
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【query_DRIsInfo_by_nutrient】發生錯誤") from e

# 向量
async def vector_query_DRIs_information(vector_text:list):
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
                  "metadata.source_type": "government_document"
                  }
              }
          },
         {
             "$project": {
                "_id": 0,
                "embedding": 0,
                "metadata.update_time": 0,
                "score": {"$meta": "vectorSearchScore"}
               }
         },
         {
             "$match": {"score": {"$gte": 0.2}}
         },
        ]

        clean_pipeline = truncate_vectors(pipeline)
        print(f"vector_query_DRIs_information -> 轉換後的 MongoDB Query: {clean_pipeline}")
        cursor = collection.aggregate(pipeline)
        results = await cursor.to_list(length=5)

        if not results:
            print("找不到符合的資訊")
            return None    
        return results
    
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【vector_query_DRIs_information】發生錯誤") from e


if __name__ == "__main__":
    async def test():
        pro = DRIsProfileInput(
            profile_name =['孕產族群 - 備孕期 (Pre-pregnancy)'],
            )
        
        nu = DRIsNutrientInput(
            nutrient_name = ["鈣 (Calcium)"]
            )
        
        return await query_DRIsInfo_by_nutrient(nu)
    
    result = asyncio.run(test())
    print(result)
    if result:
        print(len(result))