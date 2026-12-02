import re
import streamlit as st
import openpyxl
from io import BytesIO

st.set_page_config(page_title="معالج ملفات الإكسيل", layout="wide")
st.title("🚀 معالجة ملفات الإكسيل")

MOBILE_PREFIXES = ("10", "11", "12", "15")


def clean_number(val):
    """
    بترجع (القيمة_الجديدة, اتغيرت؟)
    - الخلية الفاضية  -> ما تتغيرش
    - الخلية السليمة (+20XXXXXXXXXX) -> ما تتغيرش
    - غير كده بتتصلح لو شكلها رقم مصري، ولو مش مفهومة بتتساب زي ما هي
    """
    if val is None:
        return val, False

    # أرقام حقيقية (int / float) -> نحولها لنص من غير .0 أو أس علمي
    if isinstance(val, bool):
        return val, False
    if isinstance(val, int):
        s = str(val)
    elif isinstance(val, float):
        if not val.is_integer():
            return val, False
        s = str(int(val))
    else:
        s = str(val)

    original = s
    s = s.strip()
    if s == "":
        return val, False

    # تنضيف: = + ' " مسافات شرطات أقواس
    s = re.sub(r"^[=+'\"\s]+", "", s)          # من البداية
    s = s.strip("'\" ")
    if s.endswith(".0"):
        s = s[:-2]
    s = re.sub(r"[\s\-\(\)\.]", "", s) if re.fullmatch(r"[\d\s\-\(\)\.\+]+", s) else s
    s = s.replace("+", "")
    if s.endswith(".0"):
        s = s[:-2]

    # لو مش أرقام بعد التنضيف -> مش رقم تليفون، سيبه زي ما هو
    if not s.isdigit():
        return val, False

    # تحويل الصيغ المختلفة للصيغة الدولية 20XXXXXXXXXX
    if s.startswith("0020"):                    # 0020 10xxxxxxxx
        s = s[2:]
    if s.startswith("200") and len(s) == 13:    # 2001xxxxxxxxx (صفر زيادة)
        s = "20" + s[3:]
    elif s.startswith("20") and len(s) == 12:   # سليم أصلاً
        pass
    elif s.startswith("0") and len(s) == 11:    # 01xxxxxxxxx
        s = "20" + s[1:]
    elif len(s) == 10 and s.startswith(MOBILE_PREFIXES):  # 1xxxxxxxxx
        s = "20" + s
    else:
        return val, False                       # شكل مش معروف، ما نلمسوش

    # تأكيد إن الناتج رقم مصري صحيح: 20 + (10|11|12|15) + 8 أرقام
    if not (len(s) == 12 and s[2:4] in MOBILE_PREFIXES):
        return val, False

    new_val = f"+{s}"
    changed = new_val != original
    return new_val, changed


uploaded_files = st.file_uploader(
    "ارفع ملفات الإكسيل هنا", type=["xlsx"], accept_multiple_files=True
)

col_letter = st.text_input(
    "اكتب حرف العمود اللي فيه الأرقام (مثلاً A أو B):", "B"
).strip().upper()

if uploaded_files:
    if not re.fullmatch(r"[A-Z]{1,3}", col_letter):
        st.error("حرف العمود غلط، اكتب حروف إنجليزي بس (مثلاً B).")
        st.stop()

    st.divider()
    st.subheader("الملفات الجاهزة للتحميل:")

    for uploaded_file in uploaded_files:
        wb = openpyxl.load_workbook(uploaded_file)
        sheet = wb.active

        changed_count = 0
        for row in range(1, sheet.max_row + 1):
            cell = sheet[f"{col_letter}{row}"]
            new_val, changed = clean_number(cell.value)
            if changed:
                cell.number_format = "@"
                cell.value = new_val
                changed_count += 1

        output = BytesIO()
        wb.save(output)
        processed_data = output.getvalue()

        col1, col2 = st.columns([3, 1])
        with col1:
            st.info(f"📄 {uploaded_file.name} — اتعدل {changed_count} خلية")
        with col2:
            st.download_button(
                label="تحميل المعدل 📥",
                data=processed_data,
                file_name=uploaded_file.name,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=uploaded_file.name,
            )
