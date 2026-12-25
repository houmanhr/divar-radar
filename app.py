import os, sqlite3
from pathlib import Path
from datetime import datetime
import pandas as pd
import streamlit as st
from divar_mcp import search_phones, check_market_price
from dotenv import load_dotenv

load_dotenv()
DB = Path("data/divar_radar.db")
DB.parent.mkdir(exist_ok=True)

st.set_page_config(page_title="Divar Radar", page_icon="📡", layout="wide")
st.markdown("""
<style>
html, body, [class*="css"] { direction: rtl; text-align: right; }
[data-testid="stAppViewContainer"] { direction: rtl; }
</style>
""", unsafe_allow_html=True)

def conn():
    return sqlite3.connect(DB)

def init_db():
    with conn() as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id TEXT UNIQUE,
            title TEXT NOT NULL,
            category TEXT,
            city TEXT,
            price INTEGER,
            url TEXT,
            observed_at TEXT,
            source TEXT DEFAULT 'manual'
        )
        """)
        c.execute("""
        CREATE TABLE IF NOT EXISTS watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            category TEXT,
            buy_price INTEGER,
            expected_sell INTEGER,
            extra_cost INTEGER DEFAULT 0,
            note TEXT,
            created_at TEXT
        )
        """)

def seed_demo():
    with conn() as c:
        n = c.execute("SELECT COUNT(*) FROM listings").fetchone()[0]
        if n == 0:
            demo = [
                ("demo-1","iPhone 13 128GB سالم","موبایل","تهران",24500000,"https://divar.ir","نمونه"),
                ("demo-2","Samsung A54 تمیز","موبایل","مشهد",11500000,"https://divar.ir","نمونه"),
                ("demo-3","لپ‌تاپ Lenovo ThinkPad","لپ‌تاپ","اصفهان",19800000,"https://divar.ir","نمونه"),
                ("demo-4","PS5 Slim تمیز","کنسول","شیراز",28500000,"https://divar.ir","نمونه"),
                ("demo-5","دریل شارژی Bosch","ابزار","تبریز",6200000,"https://divar.ir","نمونه"),
                ("demo-6","iPhone 12 128GB","موبایل","کرج",17800000,"https://divar.ir","نمونه"),
            ]
            now = datetime.now().isoformat(timespec="seconds")
            c.executemany("""INSERT OR IGNORE INTO listings
                (post_id,title,category,city,price,url,observed_at,source)
                VALUES (?,?,?,?,?,?,?,?)""",
                [(a,b,d,e,f,g,now,h) for a,b,d,e,f,g,h in demo])

def load_data():
    with conn() as c:
        return pd.read_sql_query("SELECT * FROM listings ORDER BY observed_at DESC", c)

def add_csv(upload):
    df = pd.read_csv(upload)
    required = {"title","category","city","price","url"}
    if not required.issubset(set(df.columns)):
        raise ValueError("ستون‌های لازم: title, category, city, price, url")
    now = datetime.now().isoformat(timespec="seconds")
    with conn() as c:
        for i, row in df.iterrows():
            pid = str(row.get("post_id", f"csv-{now}-{i}"))
            c.execute("""INSERT OR IGNORE INTO listings
            (post_id,title,category,city,price,url,observed_at,source)
            VALUES (?,?,?,?,?,?,?,?)""",
            (pid,str(row.title),str(row.category),str(row.city),int(row.price),str(row.url),now,"csv"))

init_db()
seed_demo()
st.title("📡 Divar Radar")
st.caption("نسخه اولیه پایش فرصت‌های خرید و فروش مجدد در دیوار | نسخه آزمایشی")

df = load_data()
demo_mode = (df["source"] == "نمونه").all() if not df.empty else True
if demo_mode:
    st.warning("حالت نمایشی فعال است؛ اعداد زیر داده واقعی دیوار نیستند. برای داده واقعی باید API مجاز دیوار متصل شود.")

a,b,c = st.columns(3)
a.metric("آگهی‌های ثبت‌شده", f"{len(df):,}")
b.metric("شهرهای پوشش‌داده‌شده", df["city"].nunique() if not df.empty else 0)
c.metric("دسته‌های کالا", df["category"].nunique() if not df.empty else 0)

tab1, tab2, tab3, tab4 = st.tabs(["فرصت‌های بازار", "محاسبه سود", "افزودن داده", "راهنمای اتصال دیوار"])

with tab1:
    st.subheader("آگهی‌های ثبت‌شده")
    if not df.empty:
        cats = ["همه"] + sorted(df.category.dropna().unique().tolist())
        cities = ["همه"] + sorted(df.city.dropna().unique().tolist())
        x,y = st.columns(2)
        cat = x.selectbox("دسته", cats)
        city = y.selectbox("شهر", cities)
        view = df.copy()
        if cat != "همه": view = view[view.category == cat]
        if city != "همه": view = view[view.city == city]
        st.dataframe(view[["title","category","city","price","url","observed_at","source"]],
                     use_container_width=True, hide_index=True)
        st.caption("فعلاً رتبه‌بندی تقاضا محاسبه نمی‌شود؛ برای آن به تاریخچه چندروزه/چندهفته‌ای و داده قابل اتکا نیاز داریم.")
    else:
        st.info("هنوز آگهی‌ای ثبت نشده است.")

with tab2:
    st.subheader("آیا خرید این کالا می‌صرفد؟")
    x,y,z = st.columns(3)
    buy = x.number_input("قیمت خرید (تومان)", min_value=0, value=20000000, step=500000)
    sell = y.number_input("قیمت فروش مورد انتظار (تومان)", min_value=0, value=23000000, step=500000)
    cost = z.number_input("هزینه جانبی (تومان)", min_value=0, value=500000, step=100000)
    profit = sell - buy - cost
    margin = (profit / buy * 100) if buy else 0
    q,r = st.columns(2)
    q.metric("سود خالص تخمینی", f"{profit:,.0f} تومان")
    r.metric("بازده روی پول خرید", f"{margin:.1f}%")
    if profit <= 0:
        st.error("با این اعداد خرید توجیه ندارد.")
    elif margin < 8:
        st.warning("حاشیه سود پایین است؛ هزینه‌های پنهان و چانه‌زنی را دوباره بررسی کن.")
    else:
        st.success("از نظر محاسبات اولیه قابل بررسی است؛ سلامت کالا و سرعت فروش هنوز باید بررسی شوند.")
    st.caption("این محاسبه‌گر تضمین سود یا توصیه قطعی خرید نیست.")

with tab3:
    st.subheader("ورود فایل CSV")
    st.write("اگر خروجی داده مجاز یا فایل نمونه خودت را داری، می‌توانی آن را وارد کنی.")
    sample = pd.DataFrame([
        {"post_id":"abc123","title":"نمونه گوشی","category":"موبایل","city":"تهران","price":15000000,"url":"https://divar.ir/v/xxxx"}
    ])
    st.download_button("دانلود قالب CSV", sample.to_csv(index=False).encode("utf-8-sig"), "divar_radar_template.csv", "text/csv")
    upload = st.file_uploader("فایل CSV را انتخاب کن", type=["csv"])
    if upload and st.button("وارد کردن اطلاعات"):
        try:
            add_csv(upload)
            st.success("اطلاعات وارد شد.")
            st.rerun()
        except Exception as e:
            st.error(f"خطا در فایل: {e}")

with tab4:
    st.subheader("اتصال رسمی به دیوار")
    st.markdown("""
1. وارد [پنل توسعه‌دهندگان کنار دیوار](https://divar.ir/kenar/management/apps) شو.
2. یک برنامه بساز یا برنامه موجود را باز کن.
3. درخواست دسترسی جستجوی آگهی (`SEARCH_POST`) بده.
4. پس از تأیید، API Key را دریافت کن.
5. کلید را فقط در فایل `.env` روی دستگاه/سرور خودت قرار بده؛ داخل چت یا کد عمومی نفرست.

**وضعیت اتصال فعلی:** غیرفعال تا زمان دریافت و تأیید مجوز API.

مستندات: [جستجوی آگهی در API کنار](https://github.com/divar-ir/kenar-sdk-python)
""")
    st.code("DIVAR_API_KEY=کلید_دریافتی_از_پنل", language="bash")
    st.info("در این نسخه هنوز هیچ درخواست خودکاری به دیوار ارسال نمی‌شود. پس از تأیید دسترسی و مشاهده نمونه پاسخ API، اتصال را مطابق schema رسمی فعال می‌کنیم.")

st.divider()
st.caption("Divar Radar MVP • داده‌های نمونه صرفاً برای نمایش رابط کاربری هستند.")

st.divider()
st.header("🎯 Mobile Hunter | شکارچی گوشی")

model = st.text_input("مدل گوشی", "iPhone 13 128GB")
city = st.text_input("شهر", "tehran")
limit = st.slider("تعداد آگهی", 5, 30, 20)

if st.button("🔍 شکار گوشی‌های ارزان"):
    try:
        with st.spinner("در حال جست‌وجو در دیوار..."):
            data = search_phones(model, city, limit)

        if isinstance(data, list) and len(data) == 1 and isinstance(data[0], dict):
            data = data[0]

        if isinstance(data, dict) and "items" in data:
            items = data["items"]
        elif isinstance(data, list):
            items = data
        else:
            items = []

        if items:
            st.success(f"{len(items)} آگهی پیدا شد")
            st.dataframe(
                pd.json_normalize(items),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("نتیجه‌ای پیدا نشد.")
            st.json(data)

    except Exception as e:
        st.error(f"خطا در اتصال: {e}")

if st.button("📊 بررسی قیمت بازار"):
    try:
        with st.spinner("در حال تحلیل قیمت‌ها..."):
            market = check_market_price(model, city)
        st.json(market)
    except Exception as e:
        st.error(f"خطا در تحلیل قیمت: {e}")
