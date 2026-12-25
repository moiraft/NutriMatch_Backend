from pymongo.errors import PyMongoError
from motor.motor_asyncio import AsyncIOMotorClient
import asyncio

# import nest_asyncio
# nest_asyncio.apply()

import config

_client, _db = None, None

async def get_db():
    """
    使用非同步的方式，建立資料庫連線
    """
    global _client, _db
    if _db is not None:
        return _db
    
    try:
        _client = AsyncIOMotorClient(config.MONGODB_URI, serverSelectionTimeoutMS=5000)        
        await _client.admin.command('ping')
        
        _db = _client[config.MONGODB_DATABASE]
        return _db
    
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【get_db】發生錯誤") from e

async def get_collection(collection_name: str):
    """
    從以聯線的資料庫，獲取已存在的 Collection
    以存在的 Collection：
        Product、Knowledge_base、medical_lookup、check_regulatory、DRIs_information
    """
    db = await get_db()       
    allowed_collections = {
           "Product",
           "Knowledge_base",
           "medical_lookup",
           "check_regulatory",
           "DRIs_information",
       }
    
    if collection_name not in allowed_collections:
        raise ValueError(f"錯誤：集合 '{collection_name}' 不存在")
    return db[collection_name]


if __name__ == "__main__":
    asyncio.run(get_db())