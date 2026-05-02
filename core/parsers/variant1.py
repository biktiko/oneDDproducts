import streamlit as st
import pandas as pd
from core.models import ParsedRow
from core.utils import find_column, format_field, format_weight, normalize_sku, clean_price, find_size_in_column, extract_images_v1

def get_ui_settings(df: pd.DataFrame, file_name: str):
    p_col = find_column(df, ['price', 'rrp eur'])
    n_col = find_column(df, ['name', 'article name'])
    sd_col = find_column(df, ['product_description_short'])
    d_col = find_column(df, ['product_description'])
    w_col = find_column(df, ['weight'])
    o_col = find_column(df, ['option_name'])

    detected_cols = {
        'price': p_col, 'name': n_col, 'sdesc': sd_col, 'desc': d_col, 'weight': w_col, 'option': o_col
    }
    
    size_type = st.radio(f"Формат файла: {file_name}", ["oneColumn", "manyColumns", "Игнорировать"], key=f"v1_size_{file_name}")
    
    is_combined = (size_type == "manyColumns")
    sku_col, sku_col_1, sku_col_2 = None, None, None
    
    if is_combined:
        col1_candidates = [c for c in df.columns if str(c).lower().strip() == 'number']
        col2_candidates = [c for c in df.columns if str(c).lower().strip() == 'code']
        if col1_candidates and col2_candidates:
            sku_col_1 = col1_candidates[0]
            sku_col_2 = col2_candidates[0]
            st.success(f"Для manyColumns автоматом выбраны: **{sku_col_1}** + **{sku_col_2}**")
        else:
            st.warning("Не удалось найти 'Number' или 'Code'. Выберите вручную:")
            sku_col_1 = st.selectbox(f"Первая часть SKU (Number)", df.columns.tolist(), key=f"v1_sku1_{file_name}")
            sku_col_2 = st.selectbox(f"Вторая часть SKU (Code)", df.columns.tolist(), key=f"v1_sku2_{file_name}")
    else:
        sku_candidates = [c for c in df.columns if str(c).lower().strip() == 'sku']
        if sku_candidates:
            sku_col = sku_candidates[0]
            st.success(f"Автоматом выбран столбец SKU: **{sku_col}**")
        else:
            st.warning("Столбец 'SKU' не найден. Выберите вручную:")
            sku_col = st.selectbox(f"Выберите столб SKU", df.columns.tolist(), key=f"v1_sku_{file_name}")

    option_col = o_col
    if size_type == "oneColumn":
        if o_col is None:
            option_col = st.selectbox(f"Размеры (option_name) не найдены. Выберите для {file_name}", df.columns.tolist(), key=f"v1_opt_col_{file_name}")
        else:
            st.success(f"Столбец размеров определён автоматически: **{o_col}**")
    
    st.info(f"Найдены: Цена({p_col}), Имя({n_col}), S.Desc({sd_col})")
    
    settings = {
        "is_combined": is_combined,
        "sku_col": sku_col,
        "sku_col_1": sku_col_1,
        "sku_col_2": sku_col_2,
        "size_type": size_type,
        "option_col": option_col,
        "cols": detected_cols
    }
    return settings

def extract_data(df: pd.DataFrame, settings: dict, file_name: str) -> list[ParsedRow]:
    rows = []
    cols = settings["cols"]
    sku_mode = "combined" if settings["is_combined"] else "dedicated"
    sku_col = settings["sku_col"]
    
    for row_idx in range(len(df)):
        row = df.iloc[row_idx]
        if sku_mode == "dedicated":
            raw_sku = row[sku_col]
        else:
            raw_sku = f"{format_field(row[settings['sku_col_1']])}{format_field(row[settings['sku_col_2']])}"
        
        if pd.isna(raw_sku) or not str(raw_sku).strip() or str(raw_sku).strip().lower() == 'nan':
            continue
            
        base_sku = normalize_sku(raw_sku)
        
        price = clean_price(row[cols['price']]) if cols['price'] else ""
        name = str(row[cols['name']]).strip() if cols['name'] and pd.notna(row[cols['name']]) else ""
        short_desc = str(row[cols['sdesc']]).strip() if cols['sdesc'] and pd.notna(row[cols['sdesc']]) else ""
        desc = str(row[cols['desc']]).strip() if cols['desc'] and pd.notna(row[cols['desc']]) else ""
        weight = format_weight(row[cols['weight']]) if cols['weight'] else ""
        images = extract_images_v1(row)
        
        szs = []
        if settings["size_type"] == "oneColumn":
            v = row[settings["option_col"]]
            if pd.notna(v) and str(v).strip():
                szs.append(str(v).strip())
        elif settings["size_type"] == "manyColumns":
            for c_idx in range(4, min(19, len(df.columns))):
                if str(df.iat[row_idx, c_idx]).strip() in ['***', '*']:
                    s = find_size_in_column(df, c_idx, row_idx)
                    if s: szs.append(s)
        
        sizes_dict = {}
        if settings["size_type"] != "Игнорировать":
            for sz in szs:
                sizes_dict[sz] = price
                
        rows.append(ParsedRow(
            file_name=file_name,
            base_sku=base_sku,
            price=price,
            name=name,
            short_desc=short_desc,
            desc=desc,
            weight=weight,
            images=images,
            sizes=sizes_dict
        ))
    return rows
