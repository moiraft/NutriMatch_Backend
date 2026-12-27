# NutriMatch AI

**結合 LLM 與 RAG 的保健食品智慧推薦與問答系統**
NutriMatch AI 是一套結合大型語言模型（LLM）、檢索增強生成（RAG）與 Function Calling 的智慧保健食品應用系統。透過整合營養素參考攝取量、生醫文獻及保健食品資料，提供專業衛教問答、商品資訊查詢與個人化推薦，協助使用者理解營養需求並做出更合適的保健食品選擇。

## 核心功能

- **專業衛教問答**：整合 PubMed 生醫文獻（Entrez API）及《國人膳食營養素參考攝取量》，提供具資料依據的營養與保健知識。
- **商品智慧查詢**：支援商品資訊問答、條件篩選及自然語言商品搜尋。
- **智慧商品推薦**：結合使用者需求、營養素資訊與商品資料，提供適合的保健食品建議。

## 技術架構

- **Backend**：Python、FastAPI
- **LLM Integration**：LangChain、LLM API、Function Calling
- **RAG**：Embedding、Vector Search、Retrieval-Augmented Generation
- **Database**：MongoDB
- **External API**：NCBI Entrez API / PubMed

## 系統特色

- 透過 Function Calling 動態選擇適合的資料查詢工具。
- 結合結構化資料查詢與向量檢索，提升資訊檢索的彈性。
- 利用 RAG 提供具知識來源依據的回答，降低模型產生錯誤資訊的風險。
- 採用模組化後端架構，區分 API、Tools、Services 與 Database，提升維護與擴充性。

```bash
python -m pip install -r requirements.txt
python app.py
```

## 檔案介紹

+ `app.py` 啟動網頁介面的主程式。
+ `crawl-data.py` 爬取英雄資料。
+ `create-dataset.py` 根據英雄技能建立資料集。
+ `data/datasets.json` 從 Riot API 得到的技能翻譯資料。
+ `data/icon.png` 網頁介面使用的圖示，[來源](https://www.flaticon.com/free-icon/sword_3426325?related_id=3426325)。

