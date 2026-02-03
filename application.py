# =========================================================
# 🥗 Calorie Tracker PRO (Final Stable)
# Streamlit + Supabase + Charts + Onboarding
# =========================================================

import streamlit as st
import pandas as pd
from datetime import date, timedelta
from supabase import create_client


# =========================================================
# PAGE CONFIG (clean light UI)
# =========================================================
st.set_page_config(
    page_title="Calorie Tracker",
    layout="wide",
    initial_sidebar_state="expanded"
)

# st.markdown("""
# <style>

# /* page background gradient */
# .stApp {
#     background: linear-gradient(135deg, #eef2f7, #dfe9f3);
# }

# /* padding */
# .block-container {
#     padding-top: 1.5rem;
# }

# /* ==============================
#    🔥 FROSTED GLASS METRIC CARDS
#    ============================== */
# .stMetric {
#     background: rgba(255, 255, 255, 0.25) !important;
#     backdrop-filter: blur(14px) !important;
#     -webkit-backdrop-filter: blur(14px) !important;

#     border-radius: 18px !important;
#     border: 1px solid rgba(255,255,255,0.35) !important;

#     padding: 18px !important;
#     box-shadow: 0 8px 32px rgba(0,0,0,0.08) !important;
# }

# /* smoother text */
# h1, h2, h3 {
#     font-weight: 700;
#     letter-spacing: 0.3px;
# }

# /* dataframe glass look */
# [data-testid="stDataFrame"] {
#     background: rgba(255,255,255,0.25);
#     backdrop-filter: blur(10px);
#     border-radius: 14px;
# }

# /* buttons */
# .stButton>button {
#     border-radius: 12px;
# }

# </style>
# """, unsafe_allow_html=True)



# =========================================================
# SESSION
# =========================================================
if "user" not in st.session_state:
    st.session_state.user = None


# =========================================================
# SUPABASE CONNECTION (SAFE SECRETS)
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


def bmi_calc(weight, height):
    h = height / 100
    bmi = weight / (h*h)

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

                if res.data:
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

                st.success("Account created!")


# =========================================================
# AUTH CHECK
# =========================================================
if st.session_state.user is None:
    login_page()
    st.stop()

username = st.session_state.user


# =========================================================
# FETCH PROFILE
# =========================================================
profile = get_user(username)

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
                "age": int(age),
                "height": int(height),
                "weight": int(weight),
                "activity": activity,
                "goal": goal
            }).eq("username", username).execute()

            st.rerun()

    st.stop()


# =========================================================
# SIDEBAR
# =========================================================
st.sidebar.success(f"👤 {username}")

age = int(profile["age"])
height = int(profile["height"])
weight = int(profile["weight"])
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
# TARGETS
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
# ADD MEAL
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
        "qty":int(qty),
        "calories":row["calories"]*qty,
        "protein":row["protein"]*qty,
        "carbs":row["carbs"]*qty,
        "fats":row["fats"]*qty
    }).execute()

    st.success("Added!")


# =========================================================
# TODAY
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


# =========================================================
# WEEKLY CHART
# =========================================================
st.subheader("📈 Weekly Nutrition Trends")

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
