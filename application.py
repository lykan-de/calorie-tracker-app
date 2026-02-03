# =========================================================
# 🥗 Calorie Tracker PRO FINAL
# Responsive + Frosted Glass + Weekly Reports
# =========================================================

import streamlit as st
import pandas as pd
from datetime import date, timedelta
from supabase import create_client


# =========================================================
# PAGE CONFIG
# =========================================================
st.set_page_config(
    page_title="Calorie Tracker",
    layout="wide",
    initial_sidebar_state="collapsed"   # better for phones
)


# =========================================================
# 🎨 FROSTED GLASS + RESPONSIVE CSS
# =========================================================
st.markdown("""
<style>

/* gradient background */
.stApp {
    background: linear-gradient(135deg, #eef2f7, #dfe9f3);
}

/* reduce padding */
.block-container {
    padding-top: 1rem;
    padding-left: 1rem;
    padding-right: 1rem;
}

/* glass cards */
.stMetric {
    background: rgba(255,255,255,0.25) !important;
    backdrop-filter: blur(14px);
    border-radius: 18px;
    border: 1px solid rgba(255,255,255,0.35);
    padding: 16px;
    box-shadow: 0 8px 24px rgba(0,0,0,0.08);
}

/* bigger touch buttons */
.stButton>button {
    width: 100%;
    height: 46px;
    border-radius: 12px;
    font-size: 16px;
}

/* mobile stacking */
@media (max-width: 768px) {
    .stColumns { flex-direction: column !important; }
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# SESSION
# =========================================================
if "user" not in st.session_state:
    st.session_state.user = None


# =========================================================
# SUPABASE
# =========================================================
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


# =========================================================
# LOAD FOODS
# =========================================================
@st.cache_data
def load_food():
    res = supabase.table("foods").select("*").execute()
    return pd.DataFrame(res.data)

food_df = load_food()


# =========================================================
# UTILS
# =========================================================
def get_user(username):
    res = supabase.table("users").select("*").eq("username", username).execute()
    return res.data[0] if res.data else None


def bmi_calc(w, h):
    bmi = w / ((h/100)**2)
    if bmi < 18.5: return bmi, "Underweight", "orange"
    if bmi < 25: return bmi, "Normal", "green"
    if bmi < 30: return bmi, "Overweight", "orange"
    return bmi, "Obese", "red"


# =========================================================
# LOGIN / REGISTER
# =========================================================
def login_page():

    st.title("🥗 Calorie Tracker")

    tab1, tab2 = st.tabs(["🔐 Login", "🆕 Register"])

    with tab1:
        with st.form("login"):
            u = st.text_input("Username")
            p = st.text_input("Password", type="password")

            if st.form_submit_button("Login"):
                res = supabase.table("users")\
                    .select("*")\
                    .eq("username", u)\
                    .eq("password", p)\
                    .execute()

                if res.data:
                    st.session_state.user = u
                    st.rerun()
                else:
                    st.error("Invalid credentials")

    with tab2:
        with st.form("register"):
            u = st.text_input("New Username")
            p = st.text_input("Password", type="password")

            if st.form_submit_button("Create"):
                supabase.table("users").insert({
                    "username": u,
                    "password": p
                }).execute()
                st.success("Account created!")


# =========================================================
# AUTH
# =========================================================
if st.session_state.user is None:
    login_page()
    st.stop()

username = st.session_state.user
profile = get_user(username)

if profile is None:
    st.error("User not found")
    st.stop()


# =========================================================
# FIRST TIME SETUP
# =========================================================
if not profile.get("height"):

    st.title("👋 First Time Setup")

    with st.form("setup"):
        age = st.number_input("Age", 10, 80)
        height = st.number_input("Height (cm)")
        weight = st.number_input("Weight (kg)")
        activity = st.selectbox("Activity", ["Low","Light","Moderate","High"])
        goal = st.selectbox("Goal", ["Fat Loss","Maintain","Muscle Gain"])

        if st.form_submit_button("Save"):
            supabase.table("users").update({
                "age": int(age),
                "height": int(height),
                "weight": int(weight),
                "activity": activity,
                "goal": goal
            }).eq("username", username).execute()
            st.rerun()

    st.stop()


# =========================================================
# SIDEBAR PROFILE
# =========================================================
st.sidebar.success(f"👤 {username}")

bmi, status, color = bmi_calc(profile["weight"], profile["height"])
st.sidebar.metric("BMI", round(bmi,1))
st.sidebar.markdown(f"<h4 style='color:{color}'>{status}</h4>", unsafe_allow_html=True)
st.sidebar.progress(min(bmi/40,1))

if st.sidebar.button("Logout"):
    st.session_state.user=None
    st.rerun()


# =========================================================
# DASHBOARD METRICS (2x2 grid → mobile friendly)
# =========================================================
st.title("🥗 Dashboard")

row1 = st.columns(2)
row2 = st.columns(2)

row1[0].metric("🔥 Calories", 2000)
row1[1].metric("💪 Protein", 120)
row2[0].metric("🍞 Carbs", 250)
row2[1].metric("🥑 Fats", 70)


# =========================================================
# TABS (better mobile UX)
# =========================================================
tab1, tab2, tab3 = st.tabs(["➕ Add Meal", "📋 Today", "📊 Weekly"])


# =========================================================
# ADD MEAL
# =========================================================
with tab1:

    meal_type = st.selectbox(
        "Meal Type",
        ["🍳 Breakfast","🍌 Morning Snack","🍛 Lunch",
         "☕ Evening Snack","🍽 Dinner","🌙 Post Dinner"]
    )

    dish = st.selectbox("Dish", food_df["dish"])
    qty = st.number_input("Servings", 1, 10, 1)

    if st.button("Add Meal"):
        row = food_df[food_df["dish"]==dish].iloc[0]

        supabase.table("meals").insert({
            "username":username,
            "meal_date":str(date.today()),
            "meal_type":meal_type,
            "dish":dish,
            "qty":qty,
            "calories":row["calories"]*qty,
            "protein":row["protein"]*qty,
            "carbs":row["carbs"]*qty,
            "fats":row["fats"]*qty
        }).execute()

        st.success("Added!")


# =========================================================
# TODAY
# =========================================================
with tab2:

    today_df = pd.DataFrame(
        supabase.table("meals")
        .select("*")
        .eq("username",username)
        .eq("meal_date",str(date.today()))
        .execute().data
    )

    if not today_df.empty:
        st.dataframe(today_df)


# =========================================================
# WEEKLY REPORT (W1, W2, W3)
# =========================================================
with tab3:

    start = str(date.today() - timedelta(days=30))

    week_df = pd.DataFrame(
        supabase.table("meals")
        .select("*")
        .eq("username",username)
        .gte("meal_date",start)
        .execute().data
    )

    if not week_df.empty:

        week_df["meal_date"] = pd.to_datetime(week_df["meal_date"])
        week_df["week"] = week_df["meal_date"].dt.isocalendar().week

        agg = week_df.groupby("week")[["calories","protein","carbs","fats"]].sum()
        agg.index = ["W"+str(i) for i in agg.index]

        st.dataframe(agg)
        st.bar_chart(agg)
