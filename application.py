# ======================================================
# 🥗 CALORIE TRACKER PRO (V2)
# Streamlit + Supabase + Modern UI + Charts
# ======================================================

import streamlit as st
import pandas as pd
from datetime import date, timedelta
from supabase import create_client


# ======================================================
# PAGE CONFIG (LIGHT + CLEAN)
# ======================================================
st.set_page_config(
    page_title="Calorie Tracker",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ======================================================
# SIMPLE LIGHT UI STYLING
# ======================================================
st.markdown("""
<style>
.block-container {padding-top: 2rem;}
h1, h2, h3 {font-weight: 700;}
.stMetric {background:#f7f9fc;padding:15px;border-radius:12px;}
</style>
""", unsafe_allow_html=True)


# ======================================================
# SESSION
# ======================================================
if "user" not in st.session_state:
    st.session_state.user = None


# ======================================================
# SUPABASE (SAFE SECRETS)
# ======================================================
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


# ======================================================
# LOAD FOODS (cached)
# ======================================================
@st.cache_data
def load_food():
    return pd.DataFrame(
        supabase.table("foods").select("*").execute().data
    )

food_df = load_food()


# ======================================================
# BMI
# ======================================================
def bmi_calc(w, h):
    h = h/100
    bmi = w/(h*h)

    if bmi < 18.5: return bmi, "Underweight", "orange"
    if bmi < 25: return bmi, "Normal", "green"
    if bmi < 30: return bmi, "Overweight", "orange"
    return bmi, "Obese", "red"


# ======================================================
# LOGIN PAGE
# ======================================================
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

                if len(res.data):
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


# ======================================================
# AUTH CHECK
# ======================================================
if st.session_state.user is None:
    login_page()
    st.stop()


username = st.session_state.user


# ======================================================
# LOAD PROFILE
# ======================================================
profile = supabase.table("users")\
    .select("*")\
    .eq("username", username)\
    .execute().data[0]


# ======================================================
# FIRST TIME USER CHECK
# ======================================================
if not profile.get("height"):

    st.title("👋 First time setup")

    with st.form("setup"):

        age = st.number_input("Age", 10, 80)
        height = st.number_input("Height (cm)")
        weight = st.number_input("Weight (kg)")
        activity = st.selectbox("Activity", ["Low","Light","Moderate","High"])
        goal = st.selectbox("Goal", ["Fat Loss","Maintain","Muscle Gain"])

        if st.form_submit_button("Save Profile"):

            supabase.table("users").update({
                "age":age,
                "height":height,
                "weight":weight,
                "activity":activity,
                "goal":goal
            }).eq("username", username).execute()

            st.success("Profile saved!")
            st.rerun()

    st.stop()


# ======================================================
# SIDEBAR PROFILE
# ======================================================
st.sidebar.success(f"👤 {username}")

age = profile["age"]
height = profile["height"]
weight = profile["weight"]
activity = profile["activity"]
goal = profile["goal"]

bmi, status, color = bmi_calc(weight, height)

st.sidebar.metric("BMI", round(bmi,1))
st.sidebar.markdown(
    f"<h4 style='color:{color}'>{status}</h4>",
    unsafe_allow_html=True
)
st.sidebar.progress(min(bmi/40,1))

if st.sidebar.button("Logout"):
    st.session_state.user=None
    st.rerun()


# ======================================================
# TARGET CALORIES
# ======================================================
bmr = 10*weight + 6.25*height - 5*age + 5
mult = {"Low":1.2,"Light":1.375,"Moderate":1.55,"High":1.725}[activity]
tdee = bmr*mult
target = int(tdee-500 if goal=="Fat Loss" else tdee)


# ======================================================
# HEADER
# ======================================================
st.title("🥗 Daily Tracker")


# ======================================================
# ADD MEAL WITH TYPES
# ======================================================
st.subheader("➕ Add Meal")

meal_type = st.selectbox(
    "Meal Type",
    ["🍳 Breakfast","🍌 Morning Snack","🍛 Lunch",
     "☕ Evening Snack","🍽 Dinner","🌙 Post Dinner"]
)

dish = st.selectbox("Dish", food_df["dish"])
qty = st.number_input("Servings",1,10,1)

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

    st.success("Added")


# ======================================================
# TODAY SUMMARY
# ======================================================
today = str(date.today())

df = pd.DataFrame(
    supabase.table("meals")
    .select("*")
    .eq("username",username)
    .eq("meal_date",today)
    .execute().data
)

if not df.empty:

    st.subheader("📋 Today's Meals")
    st.dataframe(df)

    total = df["calories"].sum()
    st.metric("Calories Consumed", int(total))


# ======================================================
# WEEKLY CHARTS
# ======================================================
st.subheader("📈 Weekly Nutrition Trends")

week_start = str(date.today() - timedelta(days=6))

week = pd.DataFrame(
    supabase.table("meals")
    .select("*")
    .eq("username",username)
    .gte("meal_date", week_start)
    .execute().data
)

if not week.empty:

    agg = week.groupby("meal_date")[["calories","protein","carbs","fats"]].sum()

    st.line_chart(agg)
