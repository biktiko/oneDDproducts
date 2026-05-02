import pandas as pd
from typing import List, Dict

def export_to_woocommerce(combined_rows: List[Dict], target_brand: str, weight_unit: str = "kg") -> pd.DataFrame:
    final_rows = []
    weight_header = f'Weight ({weight_unit})'
    
    header = [
        'ID', 'Type', 'SKU', 'GTIN, UPC, EAN, or ISBN', 'Name', 'Published', 'Is featured?', 
        'Visibility in catalog', 'Short description', 'Description', 'Date sale price starts', 
        'Date sale price ends', 'Tax status', 'Tax class', 'In stock?', 'Stock', 'Low stock amount', 
        'Backorders allowed?', 'Sold individually?', weight_header, 'Length (in)', 'Width (in)', 
        'Height (in)', 'Allow customer reviews?', 'Purchase note', 'Sale price', 'Regular price', 
        'Categories', 'Tags', 'Shipping class', 'Images', 'Download limit', 'Download expiry days', 
        'Parent', 'Grouped products', 'Upsells', 'Cross-sells', 'External URL', 'Button text', 
        'Position', 'Brands', 'Attribute 1 name', 'Attribute 1 value(s)', 'Attribute 1 visible', 
        'Attribute 1 global', 'Attribute 1 default', 'Meta: _wp_page_template', 
        'Meta: woodmart_sguide_select', 'Meta: _woodmart_product-background'
    ]
    
    for item in combined_rows:
        szs_dict = item['sizes']
        szs = sorted(list(szs_dict.keys()))
        is_simple = len(szs) <= 1
        
        valid_prices = []
        for sz, p in szs_dict.items():
            if p:
                try:
                    valid_prices.append(float(p))
                except:
                    pass
        
        parent_price = item['price']
        if not is_simple and valid_prices:
            p_min = min(valid_prices)
            parent_price = str(int(p_min) if p_min.is_integer() else p_min)

        v_row = {c: '' for c in header}
        v_row.update({
            'Type': 'simple' if is_simple else 'variable', 
            'SKU': item['base_sku'], 
            'Name': item['name'], 
            'Published': 1, 
            'Visibility in catalog': 'visible', 
            'Short description': item['short_desc'], 
            'Description': item['desc'], 
            'Tax status': 'taxable', 
            'In stock?': 1, 
            weight_header: item['weight'], 
            'Allow customer reviews?': 1, 
            'Regular price': parent_price if not is_simple else (szs_dict[szs[0]] if szs and szs_dict[szs[0]] else item['price']), 
            'Images': item['images'], 
            'Brands': target_brand, 
            'Attribute 1 name': 'Size' if szs else '', 
            'Attribute 1 value(s)': ','.join(szs), 
            'Attribute 1 visible': 1 if szs else '', 
            'Attribute 1 global': 1 if szs else '', 
            'Attribute 1 default': szs[0] if szs else '', 
            'Meta: _wp_page_template': 'default', 
            'Meta: woodmart_sguide_select': 'none'
        })
        final_rows.append(v_row)
        
        if not is_simple:
            for idx, val in enumerate(szs, start=1):
                variation = {c: '' for c in header}
                var_price = szs_dict[val] if szs_dict.get(val) else item['price']
                variation.update({
                    'Type': 'variation', 
                    'SKU': f"{item['base_sku']}_{val}", 
                    'Name': f"{item['name']} - {val}", 
                    'Published': 1, 
                    'Visibility in catalog': 'visible', 
                    'Tax status': 'taxable', 
                    'Tax class': 'parent', 
                    'In stock?': 1, 
                    weight_header: item['weight'], 
                    'Parent': item['base_sku'], 
                    'Position': idx, 
                    'Regular price': var_price, 
                    'Attribute 1 name': 'Size', 
                    'Attribute 1 value(s)': val, 
                    'Attribute 1 global': 1
                })
                final_rows.append(variation)

    return pd.DataFrame(final_rows)
