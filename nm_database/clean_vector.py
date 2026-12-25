def truncate_vectors(obj, max_elements=3):
    """
    遞迴掃描物件，當發現 list 裡面全都是數字且長度很長時，自動進行縮寫。
    """
    if isinstance(obj, dict):
        return {k: truncate_vectors(v, max_elements) for k, v in obj.items()}
    elif isinstance(obj, list):
        # 檢查是否為很長的純數字（向量）陣列
        if len(obj) > max_elements and all(isinstance(x, (int, float)) for x in obj[:max_elements]):
            preview = ", ".join(f"{x:.4f}" for x in obj[:max_elements])
            return f"[{preview}, ... (共 {len(obj)} 維)]"
        else:
            return [truncate_vectors(x, max_elements) for x in obj]
    return obj