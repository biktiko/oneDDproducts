import streamlit as st
import pandas as pd
from core.models import ParsedRow
from core.utils import format_field, format_weight, normalize_sku, clean_price

def get_ui_settings(df: pd.DataFrame, file_name: str):
    st.write(f"Настройки формата Вариант 2")
    
    def get_col(candidates):
        for c in df.columns:
            if str(c).strip().lower() in [cand.lower() for cand in candidates]:
                return c
        return None

    model_nr_col = get_col(["Modell-Nr.", "Modell-Nr", "Modell-Nr. "])
    code_col = get_col(["Code", " Code "])
    name_col = get_col(["Modell-Bez.", "Modell-Bez", " Modell-Bez. "])
    desc_col = get_col(["Produktdetails EN (ohne HTML)", "Produktdetails EN"])
    weight_col = get_col(["Gewicht", " Gewicht "])
    price_col = get_col(["Detailpreis", " Detailpreis "])
    size_col = get_col(["Grösse", " Grösse "])
    
    col_list = [None] + df.columns.tolist()
    
    def get_idx(val):
        return col_list.index(val) if val in col_list else 0

    col1, col2 = st.columns(2)
    with col1:
        model_nr_col = st.selectbox("Столбец Modell-Nr.", col_list, index=get_idx(model_nr_col), key=f"v2_nr_{file_name}")
        code_col = st.selectbox("Столбец Code", col_list, index=get_idx(code_col), key=f"v2_code_{file_name}")
        name_col = st.selectbox("Столбец Name", col_list, index=get_idx(name_col), key=f"v2_name_{file_name}")
        desc_col = st.selectbox("Столбец Description", col_list, index=get_idx(desc_col), key=f"v2_desc_{file_name}")
    with col2:
        weight_col = st.selectbox("Столбец Gewicht", col_list, index=get_idx(weight_col), key=f"v2_weight_{file_name}")
        price_col = st.selectbox("Столбец Detailpreis", col_list, index=get_idx(price_col), key=f"v2_price_{file_name}")
        size_col = st.selectbox("Столбец Grösse", col_list, index=get_idx(size_col), key=f"v2_size_{file_name}")

    settings = {
        "model_nr_col": model_nr_col,
        "code_col": code_col,
        "name_col": name_col,
        "desc_col": desc_col,
        "weight_col": weight_col,
        "price_col": price_col,
        "size_col": size_col,
    }
    return settings

def extract_data(df: pd.DataFrame, settings: dict, file_name: str) -> list[ParsedRow]:
    rows = []
    
    for row_idx in range(len(df)):
        row = df.iloc[row_idx]
        
        raw_nr = format_field(row[settings["model_nr_col"]]) if settings["model_nr_col"] else ""
        raw_code = format_field(row[settings["code_col"]]) if settings["code_col"] else ""
        
        raw_sku = f"{raw_nr}{raw_code}"
        
        if not raw_sku.strip() or raw_sku.strip().lower() == 'nan':
            continue
            
        base_sku = normalize_sku(raw_sku)
        
        price = clean_price(row[settings["price_col"]]) if settings["price_col"] else ""
        name = str(row[settings["name_col"]]).strip() if settings["name_col"] and pd.notna(row[settings["name_col"]]) else ""
        short_desc = "" 
        desc = str(row[settings["desc_col"]]).strip() if settings["desc_col"] and pd.notna(row[settings["desc_col"]]) else ""
        weight = format_weight(row[settings["weight_col"]]) if settings["weight_col"] else ""
        
        image_cols = ["URL Artikelbild"] + [f"URL Zusatzbild {i}" for i in range(1, 10)]
        images_list = []
        for ic in image_cols:
            actual_col = next((c for c in df.columns if str(c).strip().lower() == ic.lower()), None)
            if actual_col:
                val = row[actual_col]
                if pd.notna(val) and str(val).strip() != '' and str(val).strip().lower() != 'nan':
                    images_list.append(str(val).strip())
        
        images = ",".join(images_list)
        
        szs = []
        if settings["size_col"]:
            v = row[settings["size_col"]]
            if pd.notna(v) and str(v).strip():
                szs.append(str(v).strip())
                
        sizes_dict = {}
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
