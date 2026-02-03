# =========================================================
# 🥗 Calorie Tracker PRO
# Streamlit + Supabase + Charts + Onboarding + Safe DB
# =========================================================

import streamlit as st
import pandas as pd
from datetime import date, timedelta
from supabase import create_client


# =========================================================
# PAGE SETTINGS (light modern UI)
# =========================================================
st.set_page_config(
    page_title="Calorie Tracker",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.block-container {padding-top: 1.5rem;}
.stMetric {background:#f6f8fb;padding:14px;border-radius:12px;}
h1,h2,h3 {font-weight:700;}
</style>
""", unsafe_allow_html=True)


# =========================================================
# SESSION INIT
# =========================================================
if "user" not in st.session_state:
    st.session_state.user = None


# =========================================================
# LOAD SECRETS (SAFE)
# =========================================================
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


# =========================================================
# LOAD FOODS (cached)
# =========================================================
@st.cache_data
def load_food():
    res = supabase.table("foods").select("*").execute()
    return pd.DataFrame(res.data)

food_df = load_food()


# =========================================================
# UTIL FUNCTIONS
# =========================================================
def safe_user_fetch(username):
    res = supabase.table("users").select("*").eq("username", username).execute()
    if len(res.data) == 0:
        return None
    return res.data[0]


def bmi_calc(weight, height):
    h = height/100
    bmi = weight/(h*h)

    if bmi < 18.5: return bmi, "Underweight", "orange"
    if bmi < 25: return bmi, "Normal", "green"
    if bmi < 30: return bmi, "Overweight", "orange"
    return bmi, "Obese", "red"


def calorie_targets(age, weight, height, activity, goal):
    bmr = 10*weight + 6.25*height - 5*age + 5
    mult = {"Low":1.2,"Light":1.375,"Moderate":1.55,"High":1.725}[activity]
    tdee = bmr * mult

    if goal == "Fat Loss":
        calories = tdee - 500
    elif goal == "Muscle Gain":
        calories = tdee + 300
    else:
        calories = tdee

    protein = weight*2
    fat = (0.25*calories)/9
    carbs = (calories-(protein*4+fat*9))/4

    return int(calories), int(protein), int(carbs), int(fat)


# =========================================================
# LOGIN / REGISTER
# =========================================================
def login_page():

    st.title("🥗 Calorie Tracker")

    tab1, tab2 = st.tabs(["🔐 Login", "🆕 Register"])

    # LOGIN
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

    # REGISTER
    with tab2:
        with st.form("register"):

            u = st.text_input("New Username")
            p = st.text_input("Password", type="password")

            if st.form_submit_button("Create"):

                supabase.table("users").insert({
                    "username": u,
                    "password": p
                }).execute()

                st.success("Account created! Login now.")


# =========================================================
# AUTH CHECK
# =========================================================
if st.session_state.user is None:
    login_page()
    st.stop()


username = st.session_state.user


# =========================================================
# FETCH PROFILE SAFELY
# =========================================================
profile = safe_user_fetch(username)

if profile is None:
    st.error("User not found. Please register again.")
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


# =========================================================
# SIDEBAR PROFILE + BMI
# =========================================================
st.sidebar.success(f"👤 {username}")

age = profile["age"]
height = profile["height"]
weight = profile["weight"]
activity = profile["activity"]
goal = profile["goal"]

bmi, status, color = bmi_calc(weight, height)

st.sidebar.metric("BMI", round(bmi,1))
st.sidebar.markdown(f"<h4 style='color:{color}'>{status}</h4>", unsafe_allow_html=True)
st.sidebar.progress(min(bmi/40,1))

if st.sidebar.button("Logout"):
    st.session_state.user = None
    st.rerun()


# =========================================================
# TARGET METRICS
# =========================================================
target_cal, target_pro, target_carb, target_fat = calorie_targets(
    age, weight, height, activity, goal
)

st.title("🥗 Daily Dashboard")

c1,c2,c3,c4 = st.columns(4)
c1.metric("Calories", target_cal)
c2.metric("Protein", target_pro)
c3.metric("Carbs", target_carb)
c4.metric("Fats", target_fat)


# =========================================================
# ADD MEAL WITH TYPES
# =========================================================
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

    st.success("Added!")


# =========================================================
# TODAY SUMMARY
# =========================================================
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

    totals = df[["calories","protein","carbs","fats"]].sum()

    st.metric("Calories Consumed", int(totals["calories"]))


# =========================================================
# WEEKLY CHART
# =========================================================
st.subheader("📈 Weekly Trends")

start = str(date.today() - timedelta(days=6))

week = pd.DataFrame(
    supabase.table("meals")
    .select("*")
    .eq("username",username)
    .gte("meal_date",start)
    .execute().data
)

if not week.empty:

    agg = week.groupby("meal_date")[["calories","protein","carbs","fats"]].sum()
    st.line_chart(agg)
