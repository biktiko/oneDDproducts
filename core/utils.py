import re
import pandas as pd

SIZE_PATTERN = re.compile(r'^(\d{2,4}|[A-Z]{1,2}\d{1,2}|XS|S|M|L|XL|XXL|3XL|4XL|5XL)$', re.IGNORECASE)

def clean_price(price_val):
    if pd.isna(price_val):
        return ""
    val_str = str(price_val).replace(',', '.')
    clean_val = re.sub(r'[^\d.]', '', val_str)
    try:
        f_val = float(clean_val)
        if f_val.is_integer():
            return str(int(f_val))
        return str(f_val)
    except:
        return ""

def format_field(val):
    if pd.isna(val): return ""
    v = str(val).strip()
    if v.endswith('.0'): v = v[:-2]
    return v

def format_weight(val):
    if pd.isna(val): return ""
    if hasattr(val, 'month') and hasattr(val, 'day'):
        try:
            s = str(val)
            if '00:00:00' in s:
                return str(val.day / 100 if val.day > 9 else val.day / 10)
        except:
            pass
    v = str(val).lower().strip()
    if '00:00:00' in v:
        match = re.search(r'-(\d{2})-(\d{2})', v)
        if match:
            month = int(match.group(1))
            day = int(match.group(2))
            return str(month / 10)
    return v.replace('.0', '') if v.endswith('.0') else v

def normalize_sku(sku):
    s = str(sku).strip()
    return re.sub(r'_\d+$', '', s)

def load_file(uploaded_file):
    if uploaded_file.name.endswith('.csv'):
        return pd.read_csv(uploaded_file)
    elif uploaded_file.name.endswith(('.xls', '.xlsx')):
        return pd.read_excel(uploaded_file)
    return pd.DataFrame()

def find_column(df, hints):
    for col in df.columns:
        if str(col).lower().strip() in [h.lower() for h in hints]:
            return col
    return None

def find_size_in_column(df, col_idx, start_row_idx):
    for row_idx in range(start_row_idx - 1, -1, -1):
        val = str(df.iat[row_idx, col_idx]).strip()
        if pd.isna(df.iat[row_idx, col_idx]) or val in ('nan', 'None', ''):
            continue
        if SIZE_PATTERN.match(val):
            return val
    return None

def extract_images_v1(row):
    images = []
    for col in row.index:
        col_str = str(col).lower()
        if 'image' in col_str or 'img' in col_str or 'url' in col_str:
            val = row[col]
            if pd.notna(val) and str(val).strip() != '' and str(val).strip().lower() != 'nan':
                images.append(str(val).strip())
    return ",".join(images)
