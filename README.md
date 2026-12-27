# NutriMatch AI

**結合 LLM 與 RAG 的保健食品智慧推薦與問答系統**
NutriMatch AI 是一套結合大型語言模型（LLM）、檢索增強生成（RAG）與 Function Calling 的智慧保健食品應用系統。透過整合營養素參考攝取量、生醫文獻及保健食品資料，提供專業衛教問答、商品資訊查詢與個人化推薦，協助使用者理解營養需求並做出更合適的保健食品選擇。

```bash
python -m pip install -r requirements.txt
python app.py
```

## 核心功能

- **專業衛教問答**：整合 PubMed 醫學文獻（Entrez API）及《國人膳食營養素參考攝取量》，提供具資料依據的營養與保健知識。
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

### 檔案說明

#### 根目錄

| 檔案 | 說明 |
| :--- | :--- |
| `app.py` | 建立 FastAPI 應用程式、註冊 API Router，並啟動後端服務。 |
| `config.py` | 集中管理系統設定與環境變數，例如 API 金鑰及資料庫連線設定。 |
| `requirements.txt` | 列出專案所需的 Python 套件及相依版本。 |

#### `routes/` — API 路由

| 檔案 | 說明 |
| :--- | :--- |
| `ai_routes.py` | 定義 AI 聊天 API，接收前端請求並呼叫 LLM 服務，處理使用者對話。 |

#### `schemas/` — 輸入資料驗證

| 檔案 | 說明 |
| :--- | :--- |
| `__init__.py` | 管理 Schema 模組的匯入。 |
| `class_SearchNCBI_input.py` | 定義 NCBI 文獻檢索工具的輸入參數與資料驗證規則。 |
| `class_SearchDRIs_input.py` | 定義國人膳食營養素參考攝取量查詢工具的輸入參數與資料驗證規則。 |
| `class_ProductSpecific_input.py` | 定義指定商品查詢工具的輸入參數與資料驗證規則。 |
| `class_ProductFilter_input.py` | 定義商品條件篩選工具的輸入參數與資料驗證規則。 |
| `class_ProductbyKeyword_input.py` | 定義情境描述商品搜尋工具的輸入參數與資料驗證規則。 |

#### `services/` — 核心服務邏輯

| 檔案 | 說明 |
| :--- | :--- |
| `__init__.py` | 管理 Service 模組的匯入。 |
| `llm_service.py` | 整合 LLM、Prompt Engineering 與 Function Calling，負責處理對話及工具呼叫流程。 |
| `knowledge_drisi_service.py` | 整合國人膳食營養素參考攝取量的結構化資料查詢與向量檢索。 |
| `knowledge_nbci_service.py` | 整合 NCBI Entrez API，搜尋 PubMed 醫學文獻並整理檢索結果。 |
| `product_search_service.py` | 整合三種商品查詢方式：指定商品查詢、條件篩選及情境關鍵字搜尋。 |
| `safe_response_service.py` | 整合法規資料庫檢索結果，將資料整理為 XML 與 JSON 格式，提供 LLM 作為回答依據，以確保回覆符合相關法規規範。 |

#### `tools/` — Function Calling 工具

| 檔案 | 說明 |
| :--- | :--- |
| `__init__.py` | 管理 Tool 模組的匯入。 |
| `nm_tool_error_handler.py` | 統一處理 Tool 執行過程中的參數驗證錯誤與執行例外。 |
| `product_tools.py` | 定義商品查詢相關 Function Calling Tools，提供 LLM 呼叫商品查詢服務。 |
| `knowledge_tools.py` | 定義專業知識相關 Function Calling Tools，提供 LLM 呼叫營養知識及醫學文獻檢索服務。 |

### nm_prompt/ — LLM 提示詞管理

| 檔案 | 說明 |
| :--- | :--- |
| `__init__.py` | 管理 Prompt 模組的匯入。 |
| `answer_prompt.py` | 定義工具查詢結果的回答指令，規範 LLM 依據檢索資料生成回答，並處理資訊缺漏、無資料及商品資訊呈現等情境。 |
| `system_prompt.py` | 定義 NutriMatch AI 的角色設定、核心行為準則、服務範圍、追問策略及 Function Calling 工具選擇規則，控制 LLM 的整體對話行為。 |


#### `database/` — 資料庫存取層

| 檔案 | 說明 |
| :--- | :--- |
| `__init__.py` | 管理 Database 模組的匯入。 |
| `mongo_client.py` | 建立及管理 MongoDB 資料庫連線。 |
| `clean_vector` | 遞迴掃描資料物件，將長度較大的數值 List（如 Embedding 向量）縮寫顯示，提升除錯時的資料可讀性。 |
| `product_repository.py` | 負責 MongoDB 商品資料的查詢與存取。 |
| `knowledge_dris_repository.py` | 負責國人膳食營養素參考攝取量相關結構化資料及向量資料的查詢。 |
| `knowledge_nbci_repository.py` | 負責 NCBI 醫學文獻相關知識資料的查詢與存取。 |
| `knowledge_regulatory_repository.py` | 負責保健食品相關法規資料的查詢，包含結構化資料及向量資料檢索。 |


