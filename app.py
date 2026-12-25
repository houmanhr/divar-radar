
import streamlit as st
import pandas as pd
from divar_mcp import hunt_phones

st.set_page_config(
    page_title="Mobile Hunter",
    page_icon="🎯",
    layout="wide"
)

st.markdown("""
<style>
html, body, [class*="css"] {
    direction: rtl;
    text-align: right;
}
[data-testid="stAppViewContainer"] {
    direction: rtl;
}
</style>
""", unsafe_allow_html=True)

st.title("🎯 Mobile Hunter")
st.subheader("شکارچی خودکار گوشی‌های خوش‌قیمت دیوار")

st.info(
    "ربات آگهی‌های موبایل را جست‌وجو می‌کند، "
    "قیمت مدل‌های مشابه را مقایسه می‌کند و "
    "فرصت‌های ارزان‌تر را اولویت‌بندی می‌کند."
)

if st.button(
    "🔍 شروع شکار سراسری گوشی‌ها",
    type="primary",
    use_container_width=True
):
    try:
        with st.spinner("در حال جست‌وجوی آگهی‌ها..."):
            result = hunt_phones()

        ads = result.get("items", [])
        errors = result.get("errors", [])

        st.success("جست‌وجو به پایان رسید.")

        col1, col2 = st.columns(2)

        col1.metric(
            "کل آگهی‌های دریافتی",
            result.get("total_found", 0)
        )

        col2.metric(
            "آگهی‌های واجد شرایط",
            result.get("qualified", 0)
        )

        if ads:
            df = pd.DataFrame(ads)

            columns = {
                "title": "عنوان گوشی",
                "price_toman": "قیمت خرید (تومان)",
                "market_median": "میانه قیمت مشابه",
                "discount_percent": "اختلاف قیمت (%)",
                "comparable_count": "تعداد نمونه مشابه",
                "city": "شهر",
                "url": "لینک آگهی"
            }

            available = [
                key for key in columns
                if key in df.columns
            ]

            df = df[available].rename(columns=columns)

            st.subheader("🏆 فرصت‌های خرید")

            config = {}
            if "لینک آگهی" in df.columns:
                config["لینک آگهی"] = st.column_config.LinkColumn(
                    "مشاهده آگهی",
                    display_text="باز کردن آگهی"
                )

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True,
                column_config=config
            )

        else:
            st.warning("هیچ آگهی واجد شرایطی پیدا نشد.")

        if errors:
            st.error(
                f"{len(errors)} خطا در گروه‌های جست‌وجو:"
            )

            for index, error in enumerate(errors, 1):
                st.write(f"خطای شماره {index}")
                st.code(str(error))

    except Exception as e:
        st.error("خطا در اجرای شکارچی:")
        st.exception(e)

st.divider()

st.subheader("درباره Mobile Hunter")

st.write(
    "این ابزار برای پیدا کردن گوشی‌های ارزان‌تر از "
    "قیمت معمول آگهی‌های مشابه طراحی شده است."
)

st.warning(
    "ارزیابی سلامت واقعی گوشی، اصالت قطعات و "
    "سابقه تعمیرات نیازمند بررسی و تست حضوری است."
)

st.caption("Mobile Hunter | Divar Radar | نسخه آزمایشی")
