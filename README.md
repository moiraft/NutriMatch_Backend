# NutriMatch｜保健食品 x LLM x RAG

這是一個 LangChain 練習專案，透過 LLM 結合 Riot API 取得的英雄技能翻譯，以 Few-Shot Prompt 的方式獲得中二的技能翻譯。

```bash
pip install -r requirements.txt
```

## 檔案

+ `app.py` 啟動網頁介面的主程式。
+ `crawl-data.py` 爬取英雄資料。
+ `create-dataset.py` 根據英雄技能建立資料集。
+ `data/datasets.json` 從 Riot API 得到的技能翻譯資料。
+ `data/icon.png` 網頁介面使用的圖示，[來源](https://www.flaticon.com/free-icon/sword_3426325?related_id=3426325)。

## 用法

+ 架設 LLM Backend，請參考上面的指令。
+ (Optional) 執行 `crawl-data.py` 爬取最新版本的英雄資料。
+ (Optional) 如果有爬取新資料，需要執行 `create-dataset.py` 建立翻譯資料集。
+ 執行 `app.py` 啟動網頁介面主程式之後，可在 `http://127.0.0.1:7860/` 使用。
