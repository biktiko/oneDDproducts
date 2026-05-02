from typing import List, Dict
from core.models import ParsedRow

def merge_parsed_data(
    all_rows: List[ParsedRow], 
    file_names: List[str],
    product_logic_mode: str,
    selected_product_files: List[str],
    size_logic_mode: str,
    selected_size_files: List[str],
    primary_price: str,
    primary_name: str,
    primary_sdesc: str,
    primary_weight: str,
    desc_merge_option: str,
    primary_desc: str
):
    parsed_data_by_sku = {}
    file_skus = {fname: set() for fname in file_names}
    all_logs = []
    
    for row in all_rows:
        file_skus[row.file_name].add(row.base_sku)
        
        if row.base_sku not in parsed_data_by_sku:
            parsed_data_by_sku[row.base_sku] = {"files": {}, "sizes_by_file": {}, "images": []}
            
        if row.file_name not in parsed_data_by_sku[row.base_sku]["files"]:
            parsed_data_by_sku[row.base_sku]["files"][row.file_name] = {
                "price": row.price,
                "name": row.name,
                "short_desc": row.short_desc,
                "desc": row.desc,
                "weight": row.weight
            }
        
        if row.images:
            parsed_data_by_sku[row.base_sku]["images"].append(row.images)
        
        if row.file_name not in parsed_data_by_sku[row.base_sku]["sizes_by_file"]:
            parsed_data_by_sku[row.base_sku]["sizes_by_file"][row.file_name] = {}
            
        for sz, pr in row.sizes.items():
            if sz not in parsed_data_by_sku[row.base_sku]["sizes_by_file"][row.file_name]:
                parsed_data_by_sku[row.base_sku]["sizes_by_file"][row.file_name][sz] = pr

    if not selected_product_files:
        return [], [{"Уровень": "Ошибка", "Файл": "", "SKU": "", "Сообщение": "Выберите файлы-ориентиры."}]
        
    if "Пересечение" in product_logic_mode:
        final_sku_list = file_skus[selected_product_files[0]]
        for f in selected_product_files[1:]: 
            final_sku_list = final_sku_list.intersection(file_skus[f])
        
        all_skus = set()
        for f in selected_product_files: 
            all_skus = all_skus.union(file_skus[f])
        skipped_skus = all_skus - final_sku_list
        for s_sku in skipped_skus:
            present_in = [f for f in selected_product_files if s_sku in file_skus[f]]
            missing_in = [f for f in selected_product_files if s_sku not in file_skus[f]]
            all_logs.append({
                "Уровень": "Предупреждение", 
                "Файл": "Пересечение", 
                "SKU": s_sku, 
                "Сообщение": f"Исключен (пересечение). Есть в: {', '.join(present_in)}. Отсутствует в: {', '.join(missing_in)}."
            })
    else:
        final_sku_list = set()
        for f in selected_product_files: 
            final_sku_list = final_sku_list.union(file_skus[f])

    combined_rows = []
    for sku in final_sku_list:
        data = parsed_data_by_sku[sku]
        f_sizes = {}
        if selected_size_files:
            available_dicts = [data["sizes_by_file"].get(f, {}) for f in selected_size_files]
            if "Пересечение" in size_logic_mode and available_dicts:
                common_sizes = set(available_dicts[0].keys())
                for d in available_dicts[1:]: 
                    common_sizes = common_sizes.intersection(set(d.keys()))
                f_sizes = {s: available_dicts[0][s] for s in common_sizes}
            else: 
                f_sizes = available_dicts[0] if available_dicts else {}
            
        all_logs.append({
            "Уровень": "Инфо",
            "Файл": str(selected_size_files),
            "SKU": sku,
            "Сообщение": f"Режим размеров: {size_logic_mode[:15]}... Размеры: { {f: list(data['sizes_by_file'].get(f, {}).keys()) for f in file_names} }. Итог: {list(f_sizes.keys())}"
        })

        def pick(field, primary):
            if primary and primary in data["files"] and data["files"][primary][field]: 
                return data["files"][primary][field]
            for f in file_names:
                if f in data["files"] and data["files"][f][field]: 
                    return data["files"][f][field]
            return ""

        if desc_merge_option == "Объединить все через '|'":
            desc = " | ".join([data["files"][f]["desc"] for f in file_names if f in data["files"] and data["files"][f]["desc"]])
        else:
            desc = pick("desc", primary_desc)

        images = ",".join(list(dict.fromkeys([img.strip() for s in data["images"] if s for img in s.split(',') if img.strip()])))

        combined_rows.append({
            "base_sku": sku, 
            "name": pick("name", primary_name), 
            "price": pick("price", primary_price), 
            "short_desc": pick("short_desc", primary_sdesc), 
            "desc": desc, 
            "weight": pick("weight", primary_weight), 
            "sizes": f_sizes, 
            "images": images
        })
        
        for f in file_names:
            if f not in data["files"]: 
                all_logs.append({"Уровень": "Инфо", "Файл": f, "SKU": sku, "Сообщение": "Продукт привязан по базовому SKU, данные взяты из других файлов."})

    return combined_rows, all_logs
