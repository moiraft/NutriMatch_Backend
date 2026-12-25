# -*- coding: utf-8 -*-
from pydantic import BaseModel, Field, model_validator

class SearchNCBInput(BaseModel):
    """
    從使用者的輸入中,精確擷取保健食品成分與相關症狀描述,用於後續資料庫檢索或關鍵字轉換
    
    整合範例說明：
    範例 1：
    輸入：「吃葉黃素真的可以預防黃斑部病變嗎？想看醫學根據。」
    關鍵字擷取：
    - ingredient = "葉黃素"
    - symptom = "黃斑部病變"
    對應轉換輸出。轉換成檢索字串：
    - trans_ingredient = "(\"Lutein\"[MeSH Terms] OR \"Lutein\"[Title/Abstract])"
    - trans_symptom = "(\"Macular Degeneration\"[MeSH Terms] OR \"Macular Degeneration\"[Title/Abstract])"
    
    
    範例 2：
    輸入：「我買了蝦紅素給長輩擦眼睛,這真的有醫學根據嗎？」
    關鍵字擷取：
    - ingredient = "維生素 B2",
    - symptom = "失眠,睡不好"
    對應轉換輸出。轉換成檢索字串：
    - trans_ingredient = "(\"Riboflavin\"[MeSH Terms] OR \"Riboflavin\"[Title/Abstract])"
    - trans_symptom = "(\"Dyssomnias\"[MeSH Terms] OR \"Insomnia\"[Title/Abstract] OR \"Sleep Disturbance\"[Title/Abstract])"
    """
    ingredient: str | None = Field(
        None, 
        description=(
            "從使用者的輸入中,擷取「保健食品成分」的關鍵字,以進行 MongoDB 的關鍵字檢索。"
            "請參考類別(Class)說明中的整合範例,若無提及成分請填 None。"
            ),
        )
    symptom: str | None = Field(
        None, 
        description=(
            "從使用者的輸入中,擷取「症狀,不適感或生理跡象描述」的關鍵字,以進行 MongoDB 的關鍵字檢索。"
            "請參考類別(Class)說明中的整合範例,若無提及成分請填 None。"
            ),             
        )
    trans_ingredient:str | None = Field(
        None, 
        description=
            """
            將從使用者的輸入中,擷取出的「保健食品成分」關鍵字,轉換為可用於 NCBI Entrez E-utilities API (ESearch) 的 PubMed 檢索字串。
            規則：
            1. 翻譯為英文。 
            2. 格式採 "(\"MeSH詞\"[MeSH Terms] OR \"常用詞\"[Title/Abstract])"。
            3. 最外層必須用雙引號包裹,內層詞彙也必須用雙引號包裹。
            4. 若 MeSH 詞本身就是最常見稱呼（如 Iron）,可以兩者皆用同個詞,請不要胡亂產生非關鍵字相關的詞彙。
            
            請參考類別(Class)說明中的整合範例,若無提及成分請填 None。
            """,        
        )
    trans_symptom: str | None = Field(
        None, 
        description=
            """
            將從使用者的輸入中,擷取出的「症狀,不適感或生理跡象描述」關鍵字,轉換為可用於 NCBI Entrez E-utilities API (ESearch) 的 PubMed 檢索字串。
            規則：
            1. 翻譯為英文。 
            2. 格式採 "(\"MeSH詞\"[MeSH Terms] OR \"常用詞\"[Title/Abstract])"。
            3. 最外層必須用雙引號包裹,內層詞彙也必須用雙引號包裹。
            4. 若關於症狀的描述不只一個關鍵字,可以使用多個常用詞,最多不超過 3 個。
            
            請參考類別(Class)說明中的整合範例,若無提及成分請填 None。
            """,       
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
    def check_parameter_pairs(self) -> "SearchNCBInput":

        if (self.ingredient is None) != (self.trans_ingredient is None):
            raise ValueError("ingredient 和 trans_ingredient 必須同時填寫或同時不填。")
    
        if (self.symptom is None) != (self.trans_symptom is None):
            raise ValueError("symptom 和 trans_symptom 必須同時填寫或同時不填。")
    
        if self.ingredient is None and self.symptom is None:
            raise ValueError("必須填寫 (ingredient, trans_ingredient) 或 (symptom, trans_symptom) 其中至少一組參數。")

        return self

