# -*- coding: utf-8 -*-
from pydantic import BaseModel, Field, model_validator
from typing import Literal

# 族群
class DRIsProfileInput(BaseModel):    
    """
    根據使用者提問中,如年齡,性別,生理階段,生活習慣,這類依人群分類的資訊,精準提取對應的關鍵字以搜尋資料庫。
    以族群導向進行查詢,查詢資料庫內以「族群」為主體,對應的所需營養成分之結構化資料
    例如：
     - 孕產族群 - 備孕期 (Pre-pregnancy) -> 存有 [葉酸 (Vitamin B9), 鐵質, 碘, 鈣, 維生素 D] 各別的劑量單位,建議攝取量/足夠攝取量,上限攝取量...等資訊
    """
    profile_name: list[Literal[
         '孕產族群 - 備孕期 (Pre-pregnancy)', 
         '孕產族群 - 懷孕第一/二期 (Pregnancy Trimester 1 & 2)',
         '孕產族群 - 懷孕第三期 (Pregnancy Trimester 3)', 
         '孕產族群 - 哺乳期 (Lactation)', 
         '兒童 - 幼兒期 (1-3歲)', 
         '兒童 - 學齡前兒童 (4-6歲)',
         '兒童 - 學齡兒童 (7-12歲)', 
         '發育期青少年 / 學生 (13-18歲)',
         '成人男性 (19-50歲) / 上班族 / 久坐熬夜族 / 運動族 / 3C依賴族',
         '成人女性 (19-50歲) / 美妍保養者 / 上班族 / 外食族 / 素食族', 
         '中高齡族群 / 銀髮族 (51歲以上)'
     ]] = Field(
         [],
         description=(
             "【核心參數】必須嚴格對齊這 11 個標準族群名稱之一,不可自行修改字串。"
             "根據使用者提到的生理階段或年齡層進行多選一的映射。"
             "如果無法從使用者輸入的內容,精準判斷所屬的類別,可以略過設定其他個別的參數"
             )
    )
    
    gender: Literal["male", "female", "both"] | None = Field(
        None,
        description=(
            "使用者的生理性別。"
            "若提問提及『男生,爸爸,老公』填 male"
            "『女生,媽媽,老婆,備孕,懷孕,哺乳』填 female。"
            "若問不分性別的兒童或通用標準,或提問未特別指定性別,填 both"
            ),
     )
      
    applicable_product_tags: list[Literal[
        "兒童",
        "中高齡族群",
        "孕產族群", 
        "3C依賴族", 
        "外食族", 
        "久坐熬夜族", 
        "運動族", 
        "素食族",
        "美妍保養者", 
        "需滋補強身者", 
        "學生", 
        "上班族",
        "男性", 
        "女性",
        "發育期青少年", 
        "全齡族群"
    ]] = Field(
        [],
        description=
        """
        從使用者提問中提取的生活型態,身份或健康需求標籤。
        可選標籤範例：['上班族', '久坐熬夜族', '運動族', '3C依賴族', '美妍保養者', '外食族', '素食族', '學生']。 
        這是是大範圍的類別標籤
            - 若是孕婦或哺乳請提取 [孕產族群]
            - 若是小孩,孩子,囡,囝,小朋友,請提取 [兒童]
        如果使用者描述有更精準的描述,如備孕期,幼兒期 (1-3歲),請使用 profile_nam,,根據其提供的資訊作判斷
        """,
        )
    
    age: int | None = Field(
        None,
        ge=0,
        le=999,
        description=(
            "使用者的實際年齡,或是有提到的相關年齡限制。"
            "若使用者直接輸入年齡,請填入"
            "最小下限為 0,最大範圍上限為 999"
            ),
    )


# 營養成分
class DemographicMatrix(BaseModel):
    """
    在特定的營養素下,根據使用者提問中提到的族群分類資訊,精準提取對應的關鍵字
    族群分類資訊：年齡,性別,生理階段,生活習慣,族群標籤...
    """
    demographic_tag: Literal['發育期青少年', '兒童', '中高齡族群', '孕產族群', '全齡族群', '女性', '男性'] | None = Field(
        None,
        description="族群分類標籤,用於大類別過濾。"
    )


    gender: Literal["male", "female", "both"] | None = Field(
        None,
        description=(
            "使用者的生理性別限制。"
            "若提問提及『男生,爸爸,老公』填 male"
            "『女生,媽媽,老婆,備孕,懷孕,哺乳』填 female。"
            "若問不分性別的兒童或通用標準,或提問未特別指定性別,填 both"
            ),
    )

    age: int | None = Field(
        None,
        ge=0,
        le=999,
        description=(
            "使用者的實際年齡,或是有提到的相關年齡限制。"
            "若使用者直接輸入年齡,請填入"
            "最小下限為 0,最大範圍上限為 999"
            ),
    )

class DRIsNutrientInput(BaseModel):
    """
    根據使用者提問中,提到的特定營養成分 (如硒,葉黃素,膳食纖維),分類,精準提取對應的關鍵字以搜尋資料庫。
    在資料庫內,有依據國人膳食營養素（DRIs）第八版,整理特定營養成分對應不同族群的攝取量矩陣
    例如：
     - 硒 (Selenium) -> 存有 [兒童 (1-9歲), 青少年與成人 (13歲以上), 孕產族群 - 懷孕期, 孕產族群 - 哺乳期] 各別的攝取量矩陣
    """
    nutrient_id: list = Field(
        [],
        description=(
            "營養素的英文名稱,全部小寫,若中間有空格請用 _ 填補"
            "例如：vitamin_a"
            ),
        )
    
    nutrient_name: list[Literal[
        '葉酸 (Folate / Vitamin B9)', 
        '維生素 D (Vitamin D)', 
        '鈣 (Calcium)',
        '鐵 (Iron)', 
        '鋅 (Zinc)', 
        '葉黃素 (Lutein)',
        '維生素 A (Vitamin A)',
        '維生素 E (Vitamin E)', 
        '維生素 K (Vitamin K)',
        '維生素 C (Vitamin C)', 
        '維生素 B1 (Thiamin)',
        '維生素 B2 (Riboflavin)', 
        '菸鹼素 (Niacin / Vitamin B3)',
        '維生素 B6 (Vitamin B6)', 
        '維生素 B12 (Vitamin B12)',
        '鎂 (Magnesium)', 
        '硒 (Selenium)', 
        '蛋白質 (Protein)',
        '膳食纖維 (Dietary Fiber)'
   ]] = Field(
        [],
        description=(
            "【主文件搜尋】營養素的中文跟英文名稱。"
            "若使用者詢問特定營養素的攝取量且不指定族群,必須提取此欄位。"
            "若有提及特定的族群,請搭配 target_group"
        )
    )

    category: Literal["巨量營養素", "脂溶性維生素", "水溶性維生素", "礦物質", "其他機能性成分"] | None = Field(
        None,
        description=(
            "營養素的化學或營養學分類。"
            "若提問未指定特定營養素,但詢問大分類（如：『脂溶性維生素的攝取量通常是多少？』）時使用。"
                     ),
    )
    
    demographic: DemographicMatrix | None = Field(
        None,
        description=(
            "使用者在詢問特定營養素的前提下,又詢問特定的族群情況"
            "像是性別,年齡,族群族或是攝取量的類別（建議攝取量或是足夠攝取量）"
            "請按照設定的限制要求,從使用者輸入的內容中提取精準的關鍵字"
            ),
        )



class CombinedDRIsInput(BaseModel):
    search_mode: Literal[
        "profile_only",
        "nutrient_only",
        "knowledge_only",
        "profile_knowledge",
        "nutrient_knowledge"
        ]  = Field(
            description=
            """
            指定本次查詢 DRIs（國人膳食營養素參考攝取量）的模式。
            請根據使用者問題的查詢目標,從以下五種模式中選擇最適合的一種：
    
            1. profile_only：
               僅查詢族群導向的結構化資料。
               適用於使用者想了解特定族群的多種營養素建議攝取量,
               例如孕婦,兒童,成年男性或成年女性需要哪些營養素,
               或這些族群各營養素的建議攝取量是多少。
    
            2. nutrient_only：
               僅查詢營養素導向的結構化資料。
               適用於使用者想了解特定營養素在不同族群,年齡或生理階段
               的建議攝取量,適當攝取量或可耐受最高攝取量,
               或比較不同族群對同一營養素的需求差異。
               例如比較孕婦與一般成年女性的葉酸建議攝取量。
    
            3. knowledge_only：
               僅查詢向量知識庫中的 DRIs 相關知識。
               適用於使用者詢問營養素參考攝取量的定義,計算概念,
               訂定依據,適用原則或其他需要透過文件內容解釋的知識。
               例如詢問 RDA,AI,EAR 與 UL 的差異。
               如果問題需要查詢特定族群或營養素的實際數值,
               不應只選擇此模式。
    
            4. profile_knowledge：
               同時查詢族群導向的結構化資料與向量知識庫。
               適用於使用者想了解特定族群的營養素需求,
               並且希望獲得相關概念,官方說明或背景依據。
               例如詢問孕婦需要多少葉酸,以及為什麼需要這樣的攝取量。
    
            5. nutrient_knowledge：
               同時查詢營養素導向的結構化資料與向量知識庫。
               適用於使用者想了解特定營養素的建議攝取量,不同族群之間
               的數值差異,並希望了解相關定義,官方說明或訂定依據。
               例如詢問維生素 A 的建議攝取量與可耐受最高攝取量,
               以及兩者之間的關係。
    
            模式選擇原則：
            - 需要查詢特定族群的多種營養素資料時,優先選擇 profile_only。
            - 需要查詢特定營養素在不同族群的數值或進行比較時,
              優先選擇 nutrient_only。
            - 只需要解釋 DRIs 概念,定義或原則時,選擇 knowledge_only。
            - 需要族群結構化數值及相關知識解釋時,選擇 profile_knowledge。
            - 需要營養素結構化數值及相關知識解釋時,選擇 nutrient_knowledge。
            - 若問題同時涉及多種查詢需求,請依照主要查詢目標選擇模式；
              不可為了取得更多資料而任意選擇不相關的查詢模式。
    
            注意：
            本參數只負責決定查詢模式,不代表已經取得資料。
            請勿根據問題中的關鍵字直接猜測營養素數值；
            實際數值應以查詢取得的結構化資料為準。
            """,
        )
    
    use_profile: DRIsProfileInput | None = Field(
        None,
        description=(
            "使用「族群,人群分類」的分類作為搜尋的主體。"
            "當使用者提出的疑問,是一個或多個特定的族群,對應不定個數的營養成分"
            "例如：「懷孕一周的孕婦,需要攝取什麼營養素？」"
            ),
        )
    
    use_nutrient: DRIsNutrientInput | None = Field(
        None,
        description=(
            "使用者「營養成分,營養素」的分類作為搜尋的主體。"
            "當使用者提出的疑問是一個多個特定的營養成分,對應不定個數族群或是不指定族群"
            "例如：「葉黃素一般需要攝取多少才算足夠？」"
            ),
        )
    
    user_raw_text: str = Field(
        description="完整保留使用者的原始困擾敘述,供後續對DRIs知識庫做進一步語意權重比對（Vector Search / RAG）。",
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
    
    def check_conditional_fields(self) -> "CombinedDRIsInput":

        if self.search_mode in ("profile_only", "profile_knowledge") and self.use_profile is None:
            raise ValueError(f"當 search_mode 為 '{self.search_mode}' 時,'use_profile' 欄位為必填。")

        if self.search_mode in ("nutrient_only", "nutrient_knowledge") and self.use_nutrient is None:
            raise ValueError(f"當 search_mode 為 '{self.search_mode}' 時,'use_nutrient' 欄位為必填。")
        
        if self.search_mode in ("knowledge_only", "profile_knowledge", "nutrient_knowledge") and self.user_raw_text is None:
            raise ValueError(f"當 search_mode 為 '{self.search_mode}' 時,'raw_context' 欄位為必填。")
    
        return self
