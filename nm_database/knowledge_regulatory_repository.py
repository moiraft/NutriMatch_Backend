# -*- coding: utf-8 -*-
from .mongo_client import get_collection
from .clean_vector import truncate_vectors

from pymongo.errors import PyMongoError
import asyncio

# 結構 - 商品身分 + 效果宣稱 + 營養成分
async def get_regulatory_monographs(params: dict):
    """
    三個參數
    {
     "products": ["vitabox_001",],
     "health": ["eye_care",],
     "ingredients": ["花青素",]
     }
    """
    try:
        query = {}
        
        if params.get("products"):
            tmp = {"including products": {"$in": params["products"]}}
            query.update(tmp)
        else:
            conditions = []
            if params.get("health"):
                tmp = {"name": {"$in": params["health"]}}
                conditions.append(tmp)
                
            if params.get("ingredients"):
                tmp = {"name": {"$in": params["ingredients"]}}
                conditions.append(tmp)
            
            # 1. 確保 conditions 有值才加入 $or
            if conditions:
                query["$or"] = conditions

        # 2. 防呆：如果三個參數都是空的，直接返回 None，省去一次無效的資料庫連線
        if not query:
            print("get_regulatory_monographs -> 無有效查詢條件，跳過資料庫查詢")
            return None

        collection = await get_collection("check_regulatory")
        print(f"get_regulatory_monographs -> 轉換後的 MongoDB Query: {query}")
        
        results = await collection.find(
            query,
            {"including products": 0, "update_time": 0}
        ).to_list()
                
        if not results:
            print("找不到對應的法規資訊")
            return None    
        return results
                
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【get_regulatory_monographs】發生錯誤") from e



# 向量
async def vector_query_check_regulatory(vector_text:list):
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
                  "metadata.source_type": "regulatory_guidance" 
                  }
              }
          },
         {
             "$project": {
                 "_id": 0,
                 "text": 1,
                 "metadata.source.title": 1,
                 "metadata.source.url": 1,
                 "metadata.source.update": 1,
                 "score": {"$meta": "vectorSearchScore"}
               }
             },
         {
              "$match": {"score": {"$gte": 0.2}}
          },
        ]

        clean_pipeline = truncate_vectors(pipeline)
        print(f"vector_query_check_regulatory -> 轉換後的 MongoDB Query: {clean_pipeline}")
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
        raise RuntimeError("【vector_query_check_regulatory 】發生錯誤") from e


if __name__ == "__main__":
    async def test():
        params ={
             # "products": ["vitabox_001",],
              "health": ["eye_care",],
              "ingredients": ["花青素",],
             }
        return await vector_query_check_regulatory(vector)
    
    result = asyncio.run(test())
    print(result)
    if result:
        print(len(result))