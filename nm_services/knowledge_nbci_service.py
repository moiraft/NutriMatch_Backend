# -*- coding: utf-8 -*-
"""
pip install biopython
"""
from nm_schemas import SearchNCBInput
import config

# import asyncio
from Bio import Entrez
from pymongo.errors import PyMongoError


Entrez.email = config.ENTREZ_EMAIL
Entrez.api_key = config.ENTREZ_API_KEY

def  get_nbci_text(abs_list) -> str:
    res_text = (
        "#【Entrez API 擷取到的 PubMed 醫學文獻的標題與摘要】請以繁體中文回覆\n"
        "<pubmed_abstracts_data>\n"
        f"{abs_list}\n"
        "</pubmed_abstracts_data>\n"
        )
    return res_text
    
# NCBI API
def search_pubmed_abstracts(inputs:SearchNCBInput, query_ingredient:list|None=None, query_symptom:list|None=None) -> dict:
    """
    美國國家生物技術資訊中心（NCBI）提供的官方 API，即時調閱權威醫學文獻
    """
    try:
        result = {}
        
        # 法規
        requ_health = set()
        if query_ingredient:            
            requ_health.update(query_ingredient[0].get("category", None))         
        if query_symptom:
            requ_health.update(query_symptom[0]["category"])            
        if requ_health:
            result["requ"] = requ_health
                        
        output = []
        print("查詢 NCBI 相關醫學文章")
        if query_ingredient and query_symptom:        
            query = f'{query_ingredient[0]["pubmed_syntax_snippet"]} AND {query_symptom[0]["pubmed_syntax_snippet"]}'
            output = call_pubmed_abstracts(query)
            if output:
                result["status"] = "success"
                result["data"] = get_nbci_text(output)
                return result
            else:
                output_ingredient = call_pubmed_abstracts(query_ingredient[0]["pubmed_syntax_snippet"], 2)
                output_symptomt = call_pubmed_abstracts(query_symptom[0]["pubmed_syntax_snippet"], 2)
                output = output_ingredient + output_symptomt
                if output:
                    result["status"] = "success"
                    result["data"] = get_nbci_text(output)
                    return result
        elif query_ingredient:
            output = call_pubmed_abstracts(query_ingredient[0]["pubmed_syntax_snippet"])
            if output:
                result["status"] = "success"
                result["data"] = get_nbci_text(output)
                return result  
        elif query_symptom:
            output = call_pubmed_abstracts(query_symptom[0]["pubmed_syntax_snippet"])
            if output:
                result["status"] = "success"
                result["data"] = get_nbci_text(output)
                return result 
            
        if inputs.trans_ingredient and inputs.trans_symptom:
            query = f'{inputs.trans_ingredient} AND {inputs.trans_symptom}'
            output = call_pubmed_abstracts(query)
            if output:
                result["status"] = "success"
                result["data"] = get_nbci_text(output)
                return result
            else:
                output_ingredient = call_pubmed_abstracts(inputs.trans_ingredient, 2)
                output_symptomt = call_pubmed_abstracts(inputs.trans_symptom, 2)
                output = output_ingredient + output_symptomt
                if output:
                    result["status"] = "success"
                    result["data"] = get_nbci_text(output)
                    return result
        elif inputs.trans_ingredient:
            output = call_pubmed_abstracts(inputs.trans_ingredient)
            if output:
                result["status"] = "success"
                result["data"] = get_nbci_text(output)
                return result       
        elif inputs.trans_symptom:
            output = call_pubmed_abstracts(inputs.trans_symptom)
            if output:
                result["status"] = "success"
                result["data"] = get_nbci_text(output)
                return result
        else:
            result["status"] = "not_found"
            return result
                
    except PyMongoError as e:
        print(f"【資料庫聯線錯誤】 \n{e}")
        raise PyMongoError("資料庫連線失敗") from e
    except RuntimeError as e:
        print(f"【內部函式錯誤】\n{str(e)}")
        raise RuntimeError("【內部函式】發生錯誤") from e
    except Exception as e:
        print(f"【未預期的錯誤】 \n{e}")
        raise RuntimeError("【search_pubmed_abstracts】發生錯誤") from e
    
    
def call_pubmed_abstracts(query:str, max_results:int=3) -> str:
    """
    搜尋 PubMed 文獻並回傳結構化的標題與摘要文字
    """
    try:
        # 執行 ESearch：尋找符合關鍵字的文獻 ID (PMID)
        search_handle = Entrez.esearch(db="pubmed", term=query, retmax=max_results)
        search_results = Entrez.read(search_handle)
        search_handle.close()
        
        id_list = search_results.get("IdList", [])
        if not id_list:
            print(f"未能找到關於 '{query}' 的相關 PubMed 科學文獻")
            return []
        
        # 執行 EFetch：利用 ID 清單抓取文獻的詳細 XML 資料
        fetch_handle = Entrez.efetch(
            db="pubmed", 
            id=",".join(id_list), 
            retmode="xml"
        )
        fetch_results = Entrez.read(fetch_handle)
        fetch_handle.close()
        
        articles_summary = []
        
        # 解析 XML（Biopython 會自動將 XML 轉為 Python 字典/列表）
        for i, article in enumerate(fetch_results.get("PubmedArticle", [])):
            medline_citation = article.get("MedlineCitation", {})
            article_data = medline_citation.get("Article", {})
            
            # 撈取標題
            title = article_data.get("ArticleTitle", "無標題")
            
            # 撈取摘要 (Abstract)
            abstract_text = ""
            abstract_dict = article_data.get("Abstract", {})
            if "AbstractText" in abstract_dict:
                # 摘要有時由多個段落組成，將其合併成一段字串
                abstract_text = " ".join([str(p) for p in abstract_dict["AbstractText"]])
            else:
                abstract_text = "未提供摘要。"
            
            pmid = id_list[i]
            url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
            
            articles_summary.append({
                "title": title,
                "pmid": pmid,
                "url": url,
                "abstract": abstract_text[:1500] # 限制摘要長度
            })
            
        return articles_summary

    except Exception as e:
        raise RuntimeError("呼叫 PubMed API 時發生錯誤") from e

if __name__ == "__main__":
    input_test = SearchNCBInput(ingredient="葉黃素",
                                # symptom="骨質疏鬆",
                                trans_ingredient="",
                                # trans_symptom="",
                                user_raw_text="", hyde_template="",)
    result = search_pubmed_abstracts(input_test)
    if result["status"] == "success":
        # print(result["data"])
        if result["is_recommended"]:
            print(result["rec_id"])