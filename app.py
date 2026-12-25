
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
</style>
""", unsafe_allow_html=True)

st.title("🎯 Mobile Hunter")
st.subheader("شکار خودکار گوشی‌های خوش‌قیمت دیوار")

st.info(
    "ربات آگهی‌های گوشی را بررسی می‌کند، "
    "قیمت‌ها را مقایسه می‌کند و فرصت‌های ارزان‌تر را اولویت می‌دهد."
)

if st.button("🔍 شروع شکار سراسری گوشی‌ها", type="primary",
             use_container_width=True):

    try:
        with st.spinner("در حال جست‌وجوی آگهی‌ها... لطفاً صبر کن"):
            result = hunt_phones()

        ads = result.get("items", [])

        st.success("جست‌وجو تمام شد.")

        a, b = st.columns(2)
        a.metric("کل آگهی‌های دریافتی",
                 result.get("total_found", 0))
        b.metric("آگهی‌های واجد شرایط",
                 result.get("qualified", 0))

        if ads:
            df = pd.DataFrame(ads)

            columns = {
                "title": "مدل و عنوان گوشی",
                "price_toman": "قیمت آگهی (تومان)",
                "market_median": "میانه قیمت مشابه (تومان)",
                "discount_percent": "اختلاف قیمت (%)",
                "comparable_count": "تعداد نمونه مشابه",
                "city": "شهر",
                "url": "لینک آگهی"
            }

            available = [
                key for key in columns if key in df.columns
            ]

            df = df[available].rename(columns=columns)

            st.subheader("🏆 بهترین فرصت‌های خرید")

            if "لینک آگهی" in df.columns:
                st.dataframe(
                    df,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "لینک آگهی": st.column_config.LinkColumn(
                            "مشاهده آگهی",
                            display_text="باز کردن آگهی"
                        )
                    }
                )
            else:
                st.dataframe(
                    df,
                    use_container_width=True,
                    hide_index=True
                )

        else:
            st.warning("آگهی واجد شرایطی پیدا نشد.")

        errors = result.get("errors", [])
        if errors:
            st.warning(
                f"{len(errors)} خطا در بعضی گروه‌های جست‌وجو رخ داد."
            )

    except Exception as e:
        st.error(f"خطا در اجرای شکارچی: {e}")

st.divider()

st.caption(
    "Mobile Hunter | Divar Radar | نسخه آزمایشی"
)

st.warning(
    "رتبه‌بندی بر اساس داده‌های دریافتی و عنوان آگهی است. "
    "سلامت واقعی گوشی، اصالت قطعات و وضعیت تعمیرات "
    "بدون بررسی و تست قابل تأیید نیست."
)
