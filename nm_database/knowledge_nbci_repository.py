from .mongo_client import get_collection

from pymongo.errors import PyMongoError
import asyncio


async def get_definition_science(ingredient:str):
    """
    搜尋，營養成分的醫學專有名詞
    """
    try:
        collection = await get_collection("medical_lookup")
        pipeline = [
          {
            "$search": {
              "index": "medical_lookup_index",
              "text": {
                "query": ingredient,
                "path": "search_keywords"
              }
            }
          },
          { # 限制回傳的欄位，只要 pubmed_syntax_snippet 與比對成功的關鍵字即可
            "$project": {
              "_id": 1,
              "category": 1,
              "search_keywords": 1,
              "pubmed_syntax_snippet": 1,
              "score": {"$meta": "searchScore"}
            }
          },
          {        
            "$limit": 1
          },
          {
              "$match": {"score": {"$gte": 0.2}}
          },
        ]
        
        print(f"get_definition_science -> 轉換後的 MongoDB Query: {pipeline}")
        cursor = collection.aggregate(pipeline)
        results = await cursor.to_list(length=1)
        
        if not results:
            print("找不到符合的醫學專有名詞")
            return None    
        return results
    
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【get_definition_science】發生錯誤") from e

async def get_safety_contraindication(symptom:str):
    """
    搜尋，症狀描述可解析得名詞
    """
    try:
        collection = await get_collection("medical_lookup")
        pipeline = [
          {
            "$search": {
              "index": "medical_lookup_index",
              "text": {
                "query": symptom,
                "path": "search_keywords"
              }
            }
          },
          { # 限制回傳的欄位，只要 pubmed_syntax_snippet 與比對成功的關鍵字即可
            "$project": {
              "_id": 1,
              "category": 1,
              "search_keywords": 1,
              "pubmed_syntax_snippet": 1,
              "score": {"$meta": "searchScore"}
            }
          },
          {        
            "$limit": 1
          },
          {
              "$match": {"score": {"$gte": 0.2}}
          },
        ]
        
        print(f"get_safety_contraindication -> 轉換後的 MongoDB Query: {pipeline}")
        cursor = collection.aggregate(pipeline)
        results = await cursor.to_list(length=1)
        
        if not results:
            print("找不到符合的症狀")
            return None
        return results
    
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【get_safety_contraindication】發生錯誤") from e


if __name__ == "__main__":
    async def test():
        # 1. 查詢成分
        ingredient = "鈣"
        result_ing = await get_definition_science(ingredient)
        if result_ing:
            print(f"匹配成分：{result_ing[0]}")
        
        print('--'*20)
        
        # 2. 查詢症狀
        symptom = "骨質"
        result_sym = await get_safety_contraindication(symptom)
        if result_sym:
            print(f"匹配症狀：{result_sym[0]}")
            
    asyncio.run(test())