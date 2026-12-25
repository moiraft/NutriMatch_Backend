# -*- coding: utf-8 -*-
from pymongo.errors import PyMongoError


def get_regulatory_text(vector_requ:list|None=None, object_requ:list|None=None) -> dict:
    try:
        result = {}
       
        if object_requ is None and vector_requ is None:
            result["status"] = "not_found"
            return result
        
        clean_vector = []
        if vector_requ:
            for doc in vector_requ:
                tmp = {}
                tmp["text"] = doc["text"]
                tmp["source"] = {
                    "title": doc["metadata"]["source"]["title"],
                    "url": doc["metadata"]["source"]["url"],
                    "update_time": doc["metadata"]["source"]["update"],
                    }
                clean_vector.append(tmp)
            vector_requ = clean_vector
            
            structured_config = {
                "product_category": {
                    "tag": "product_category_rules",
                    "title": "產品身分與類別規範"
                },
                "health_claim": {
                    "tag": "health_claim_rules",
                    "title": "健康訴求與用語規範"
                },
                "ingredients_category": {
                    "tag": "ingredient_specific_rules",
                    "title": "成分專屬指引與注意事項"
                }
            }
     
            structured_grouped = {cfg["tag"]: [] for cfg in structured_config.values()}
       
        if object_requ:
            for item in object_requ:
                item_type = item.get("type")
                if item_type in structured_config:
                    tag_name = structured_config[item_type]["tag"]
                    structured_grouped[tag_name].append(item)

        xml_sections = []
        
        # 向量資料
        xml_sections.append("<regulatory_chunk_vector>")
        if vector_requ:
            text = (
                "##【上位法規紅線與認定準則】\n"
                "<vector_search_output>"
                f"{vector_requ}"
                "</vector_search_output>\n"
                )
            xml_sections.append(text)
        else:
            xml_sections.append("Not Found")
        xml_sections.append("</regulatory_chunk_vector>\n")
        
        # 結構資料
        for raw_type, cfg in structured_config.items():
            tag = cfg["tag"]
            items = structured_grouped[tag]
        
            xml_sections.append(f"<{tag}>")
            if items:
                for item in items:
                    name = item.get("name", "未命名項目")
                    rules = item.get("response_rules", [])
                    high_risks = item.get("high_risk_claims", [])
    
                    section_md = [
                        f"###【{cfg['title']}】 {name}",
                        "- **合規宣稱/回覆規則**:"
                    ]
                    
                    # 處理合規宣稱規則
                    if rules:
                        for rule in rules:
                            section_md.append(f"  • {rule}")
                    else:
                        section_md.append("  • 無特定宣稱規則。")
                    
                    # 處理高風險/禁止宣稱
                    if high_risks:
                        section_md.append("- **高風險/禁止宣稱**:")
                        for risk in high_risks:
                            section_md.append(f"  ⚠️ {risk}")
    
                    xml_sections.append("\n".join(section_md))
            else:
                xml_sections.append("Not Found")
            xml_sections.append(f"</{tag}>\n")
                   
                
        combined_sections = "\n".join(xml_sections)
        requ_text =(
            "#【法規與產品規範依據】以下是針對使用者提問檢索到的，回答時請根據規範並注意用詞跟描述方式：\n"
            f"{combined_sections}"  
            )
        
        result["status"] = "success"
        result["data"] = requ_text
        return result
         
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except RuntimeError as e:
        print(f"【內部函式錯誤】\n{str(e)}")
        raise RuntimeError("【內部函式】發生錯誤") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【get_regulatory_text】發生錯誤") from e

if __name__ == "__main__":
    params = {
        # "products": ["vitabox_001",]
        "health": ["eye_care",],
        "ingredients": ["花青素",]
        }
    hyde = "本產品專為眼睛保健（eye_care）研發，核心成分包含高濃度的花青素（Anthocyanins），萃取自頂級野生山桑子與黑醋栗。花青素具有強大的抗氧化能力，能有效促進眼部微血管的血液循環、舒緩長時間注視螢幕帶來的雙眼酸澀與微血管疲勞，並加速視紫質的再生，全面優化視覺敏銳度。"
    result = get_regulatory_text(hyde, params)
    print(result)