# -*- coding: utf-8 -*-
from pydantic import BaseModel, Field, model_validator
from typing import Literal


class AgeRange(BaseModel):
    """使用者提到的年齡範圍"""
    min: int | None = Field(None, description="最小年齡限制,例如使用者說『10歲以上』則 min 為 10")
    max: int | None = Field(None, description="最大年齡限制。例如使用者說『5歲以下』則 max 為 5")
    
# 給定條件篩選
class QueryProductInput(BaseModel):
    """
    請從使用者輸入的內容中，精準擷取保健食品的篩選條件。
    必須仔細分析語意，只擷取明確提及的參數，切勿自行通靈或猜測。
    """
    brand: Literal["仲安家", "VITABOX"] | None = Field(
        None,
        description="使用者明確指定的品牌名稱。若未提及請保持 None。",
        )
    
    ingredients: list[str] = Field(
        default_factory=list,
        description="使用者明確提到的保健食品中文成分列表（資料庫以中文儲存）。若未提及請保持空列表。",
        examples=["葉黃素", "B群"],
        )
   
    target_audiences: list[Literal["兒童", "中高齡族群", "孕產族群", "3C依賴族", "外食族", "久坐熬夜族", "運動族", "素食族", "美妍保養者", "需滋補強身者", "學生", "上班族", "男性", "女性", "發育期青少年", "全齡族群"]] = Field(
        default_factory=list,
        description="目標對象族群。僅可選擇列表中提供的標準族群名稱，若無對應請保持空列表，切勿自行虛構。",   
        )

    target_age: int | None = Field(
        None, 
        ge=0,
        le=120,
        description="使用者提到的特定年齡單一數字。若提到的是範圍請使用 target_age_range。範例：『5歲小孩』填入 5。"
        )
    target_age_range: AgeRange | None = Field(
        None,
        description="使用者提到的年齡範圍。若提到的是單一特定年齡請使用 target_age。"
        )

    pregnancy_safe: Literal["consult_doctor", "safe", "avoid"] | None = Field(
        None,
        description=(
            "【安全性警示】孕婦食用安全性篩選。\n"
            "- 'safe': 明確表明是孕婦要吃，或尋找孕婦安全產品。\n"
            "- 'avoid': 特別強調要避開孕婦不能吃的成分。\n"
            "- 'consult_doctor': 提及孕婦吃此成分是否需看醫生或有相關安全疑慮。"
        ),
    )
    breastfeeding_safe: Literal["consult_doctor", "safe", "avoid"] | None = Field(
        None,
        description=(
            "【安全性警示】哺乳期食用安全性篩選。\n"
            "- 'safe': 尋找哺乳期安全的產品。\n"
            "- 'avoid': 強調要避開哺乳期禁忌成分。\n"
            "- 'consult_doctor': 提及需要諮詢醫生。"
        ),
    )

    anticoagulant_warning: bool = Field(
        False,
        description="【安全性警示】是否與抗凝血藥物有交互作用。使用者提及『在服抗凝血劑』,『吃通血管的藥』或『有血栓/中風病史』時設為 true。",
    )
    
    hypoglycemic_warning: bool = Field(
        False,
        description="【安全性警示】是否影響血糖。使用者提及『在服用降血糖藥』,『糖尿病在控制』時設為 true。",
    )
    
    antibiotic_interval: bool = Field(
        False,
        description="【安全性警示】是否需與西藥抗生素間隔。使用者提及『最近在吃抗生素』,『感冒服抗生素』時設為 true。",
    )
    
    kidney_caution: bool = Field(
        False,
        description="【安全性警示】腎臟病患者是否需慎用。使用者提及『腎臟不好』,『有洗腎』,『腎功能不全』時設為 true。",
    )

    allergens: list[str] = Field(
        default_factory=list,
        description="【安全性警示】需要避開的食物過敏原（如：牛奶,大豆）。若未提及請保持空列表。",
        examples=['大蒜', '牛奶', '大豆', '甲殼類', '芝麻', '燕窩', '魚類'],
    )

    search_mode: Literal["ALL", "ANY"] = Field(
        "ANY",
        description="條件篩選的全局邏輯模式。若所有提及條件必須同時滿足設為 'ALL'；若多條件屬於多選一,看哪種符合都行設為 'ANY'。",
    )
    
    user_raw_text: str = Field(
        description="完整保留使用者的原始困擾與提問敘述，用於商品知識庫向量搜尋（Vector Search / RAG）之語意權重比對。",
        )
    
    
    hyde_template: str = Field(
        description="依據使用者提問模擬生成的台灣衛福部食安與廣告法規虛擬文本（HyDE），用於法規向量資料庫搜尋。",
        )
    
    @model_validator(mode="after")
    def safety_and_conflict_double_check(self) -> "QueryProductInput":
        """
        整合驗證器：處理 search_mode 驗證,年齡互斥抹除，以及基於原始文本的安全性警示二次校正。
        """        
        if self.search_mode not in ("ALL", "ANY"):
            raise ValueError("search_mode 必須是 'ALL' 或 'ANY'")
    
        # 年齡互斥處理：若兩者皆有，默默以範圍優先，抹除特定單一數字
        if (self.target_age is not None) and (self.target_age_range is not None):
            self.target_age = None        
    
        # 原始文本安全性警示關鍵字自動校正
        if self.user_raw_text:
            text = self.user_raw_text
            
            kidney_keywords = ["腎", "洗腎", "透析", "kidney"]
            if any(kw in text for kw in kidney_keywords):
                self.kidney_caution = True
    
            anticoagulant_keywords = ["抗凝血", "薄血", "通血管", "阿斯匹靈"]
            if any(kw in text for kw in anticoagulant_keywords):
                self.anticoagulant_warning = True
    
            hypoglycemic_keywords = ["低血糖", "血糖低", "血糖掉", "降血糖", "糖尿病", "控糖", "胰島素", "冒冷汗", "手抖"]
            if any(kw in text for kw in hypoglycemic_keywords):
                self.hypoglycemic_warning = True
    
            antibiotic_keywords = ["抗生素", "消炎藥"]
            if any(kw in text for kw in antibiotic_keywords):
                self.antibiotic_interval = True
            
            preg_keywords = ["孕", "懷孕", "大肚", "備孕", "因仔", "pregnancy"]
            if any(kw in text for kw in preg_keywords):
                if self.pregnancy_safe is None:
                    if any(avoid_kw in text for avoid_kw in ["避開", "不能吃", "禁忌", "不行"]):
                        self.pregnancy_safe = "avoid"
                    else:
                        # 只要提到孕婦相關字眼且大模型漏填，一律保守設定為需要諮詢醫生
                        self.pregnancy_safe = "consult_doctor"
    
            feed_keywords = ["哺乳", "餵奶", "母乳", "退奶", "退奶食物", "breastfeeding"]
            if any(kw in text for kw in feed_keywords):
                if self.breastfeeding_safe is None:
                    if any(avoid_kw in text for avoid_kw in ["避開", "不能吃", "退奶", "禁忌"]):
                        self.breastfeeding_safe = "avoid"
                    else:
                        # 一律保守設定為需要諮詢醫生
                        self.breastfeeding_safe = "consult_doctor"
            
        return self
