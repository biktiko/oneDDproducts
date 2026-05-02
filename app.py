import streamlit as st
import pandas as pd
import io

from core.utils import load_file
from core.parsers.variant1 import get_ui_settings as get_ui_settings_v1, extract_data as extract_data_v1
from core.parsers.variant2 import get_ui_settings as get_ui_settings_v2, extract_data as extract_data_v2
from core.merger import merge_parsed_data
from core.exporter import export_to_woocommerce

st.set_page_config(page_title="onedd. Экспорт продуктов", layout="wide")
st.title("Генератор продуктов onedd")

uploaded_files = st.file_uploader("Загрузите файлы брендов (.xlsx, .csv)", type=['xlsx', 'csv'], accept_multiple_files=True)

if uploaded_files:
    st.write("### Настройки файлов")
    file_settings = {}
    dataframes = {}

    for file in uploaded_files:
        df = load_file(file)
        dataframes[file.name] = df
        
        with st.expander(f"Настройки: {file.name}", expanded=True):
            variant = st.radio(f"Формат импорта для {file.name}", ["Вариант 1 (Стандартный)", "Вариант 2 (Новый)"], key=f"variant_{file.name}")
            
            if variant == "Вариант 1 (Стандартный)":
                settings = get_ui_settings_v1(df, file.name)
                file_settings[file.name] = {"variant": "v1", "settings": settings}
            else:
                settings = get_ui_settings_v2(df, file.name)
                file_settings[file.name] = {"variant": "v2", "settings": settings}

    st.write("### Общие настройки")
    target_brand = st.text_input("Введите название Бренда (столбец Brands для variable)")
    
    weight_unit = st.radio("Единица измерения веса (в заголовке экспорта)", ["kg", "lbs"], index=1)
    
    file_names = list(dataframes.keys())
    
    st.write("#### Правила включения продуктов")
    product_logic_mode = st.radio("Как фильтровать список продуктов?", [
        "Объединение (Хотя бы в одном из выбранных файлов)",
        "Пересечение (Только те, что есть во ВСЕХ выбранных файлах)"
    ])
    
    selected_product_files = st.multiselect("Выберите файлы-ориентиры:", file_names, default=file_names)

    st.write("#### Правила подсчета размеров")
    size_logic_mode = st.radio("Как фильтровать доступные размеры?", [
        "Брать размеры только из ОДНОГО приоритетного файла",
        "Брать только ОБЩИЕ размеры из выбранных файлов (Пересечение)"
    ])
    
    if size_logic_mode == "Брать размеры только из ОДНОГО приоритетного файла":
        primary_size_file = st.selectbox("Выберите файл-ориентир для размеров:", file_names)
        selected_size_files = [primary_size_file]
    else:
        selected_size_files = st.multiselect("Выберите файлы для поиска общих размеров:", file_names, default=file_names)

    st.write("#### Разрешение конфликтов данных")
    primary_price = st.selectbox("Цена", file_names) if file_names else None
    primary_name = st.selectbox("Name", file_names) if file_names else None
    primary_sdesc = st.selectbox("Short Description", file_names) if file_names else None
    primary_weight = st.selectbox("Weight", file_names) if file_names else None
    
    desc_merge_option = "Выбрать приоритетный файл"
    if len(file_names) > 1:
        desc_merge_option = st.radio("Как объединять Description?", ["Выбрать приоритетный файл", "Объединить все через '|'"])
    primary_desc = st.selectbox("Description", file_names) if (file_names and desc_merge_option == "Выбрать приоритетный файл") else None

    if st.button("Сгенерировать экспорт"):
        all_parsed_rows = []
        for file_name in file_names:
            df = dataframes[file_name]
            f_cfg = file_settings[file_name]
            if f_cfg["variant"] == "v1":
                rows = extract_data_v1(df, f_cfg["settings"], file_name)
            else:
                rows = extract_data_v2(df, f_cfg["settings"], file_name)
            all_parsed_rows.extend(rows)
            
        combined_rows, all_logs = merge_parsed_data(
            all_parsed_rows, file_names, product_logic_mode, selected_product_files,
            size_logic_mode, selected_size_files, primary_price, primary_name,
            primary_sdesc, primary_weight, desc_merge_option, primary_desc
        )
        
        if not combined_rows:
            st.error("Нет данных для экспорта.")
            st.stop()
            
        res_df = export_to_woocommerce(combined_rows, target_brand, weight_unit)
        
        if all_logs:
            st.write("### Логи обработки")
            log_df = pd.DataFrame(all_logs)
            lvl = st.selectbox("Фильтр логов:", ["Все"] + log_df["Уровень"].unique().tolist())
            st.dataframe(log_df if lvl == "Все" else log_df[log_df["Уровень"] == lvl], use_container_width=True)
            l_buf = io.BytesIO()
            with pd.ExcelWriter(l_buf) as w: log_df.to_excel(w, index=False)
            st.download_button("📥 Скачать Логи", l_buf.getvalue(), "logs.xlsx")

        st.success(f"Готово! Строк: {len(res_df)}")
        st.dataframe(res_df, use_container_width=True)
        c1, c2 = st.columns(2)
        with c1:
            eb = io.BytesIO()
            with pd.ExcelWriter(eb) as w: res_df.to_excel(w, index=False)
            st.download_button("📥 Excel", eb.getvalue(), "export.xlsx")
        with c2: 
            st.download_button("📥 CSV", res_df.to_csv(index=False).encode('utf-8-sig'), "export.csv")