# -*- coding: utf-8 -*-
from pydantic import BaseModel, Field, model_validator

# 精準商品
class GetProductInput(BaseModel):
    
    id_list: list[str] | None = Field(
        None,
        description="精準的商品 ID 列表,若無則不填。",
        examples=[["product_012", "vitabox_001"]]
        )
    
    name: list[str] | None = Field(
        None,
        description="精準的商品名稱關鍵字,若無則不填。",
        examples=[["仲安家葉黃素活力精華飲", "【晶亮n®】FloraGLO® 游離型葉黃素+雙重花青素+番茄萃取物"]]
        )
    
    user_raw_text: str = Field(
        description="完整保留使用者的原始困擾敘述,以供後續對商品知識庫做進一步語意權重比對（Vector Search / RAG）。",
        )
    
    hyde_template: str = Field(
        description=
        """
        你是一位衛福部食品法規審查專家。
        請針對使用者的口語提問,生成一段最能代表相關衛福部法規條文與審查標準的「虛擬法規文本摘要」,此文本將直接作為向量資料庫搜尋的 Query 參數。
        
        【使用者提問】：{question}
        
        【生成要求】：
        1. 嚴格禁止任何開場白,結語或對話用語（例如：不允許出現「好的」,「以下是...」,「報告」等）。
        2. 直接輸出法規內容,模擬台灣《食安法》第28條,衛福部廣告認定準則（附件一/附件二/附件三）或《健康食品管理法》的條文用語風格。
        3. 內容必須包含：相關法規條文名稱,核心禁止/許可用語,法律風險判斷依據（如：涉及醫療效能,誇大不實,或屬常規生理功能）。
        4. 字數請控制在 150 - 250 字之間,保持法律名詞高度密集。
        
        【虛擬法規文本】：
        """,
        )
    
    
    @model_validator(mode="after")
    def check_at_least_one(self) -> "GetProductInput":
        # 檢查是否至少有一個參數不是 None
        has_any = any(
            v is not None
            for v in [self.id_list, self.name]
        )

        if not has_any:
            raise ValueError(
                "必須填寫 id_list 或 name 其中至少一個參數。"
            )
        return self