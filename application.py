# =========================================================
# 🥗 CALORIE TRACKER (FULL CLOUD VERSION)
# Streamlit + Supabase + Postgres
# =========================================================

import streamlit as st
import pandas as pd
from datetime import date
from supabase import create_client


# =========================================================
# PAGE CONFIG
# =========================================================
st.set_page_config(
    page_title="Calorie Tracker",
    layout="wide"
)


# =========================================================
# 🔑 SESSION STATE INIT (VERY IMPORTANT)
# =========================================================
if "user" not in st.session_state:
    st.session_state.user = None


# =========================================================
# 🔥 SUPABASE CONFIG (PASTE YOUR KEYS)
# =========================================================

SUPABASE_URL = st.secrets["https://vnqvmhyirhyschknljoo.supabase.co"]
SUPABASE_KEY = st.secrets["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InZucXZtaHlpcmh5c2Noa25sam9vIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzAxMTE5NTQsImV4cCI6MjA4NTY4Nzk1NH0.c0S0gnRRmikmh4xkjSsfv54uBbZSIDaxBGFl5zxTgFQ"]


supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


# =========================================================
# 🍲 LOAD FOOD MASTER FROM DATABASE
# Cached → loads once only (fast)
# =========================================================
@st.cache_data
def load_food():
    data = supabase.table("foods").select("*").execute().data
    return pd.DataFrame(data)

food_df = load_food()


# =========================================================
# 📊 BMI CALCULATOR
# =========================================================
def calculate_bmi(weight, height_cm):

    height_m = height_cm / 100
    bmi = weight / (height_m ** 2)

    if bmi < 18.5:
        status = "Underweight"
        color = "orange"
    elif bmi < 25:
        status = "Normal"
        color = "green"
    elif bmi < 30:
        status = "Overweight"
        color = "orange"
    else:
        status = "Obese"
        color = "red"

    return round(bmi, 1), status, color


# =========================================================
# 🔐 LOGIN / REGISTER PAGE
# =========================================================
def login_page():

    st.title("🔐 Login")

    tab1, tab2 = st.tabs(["Login", "Register"])

    # ---------------- LOGIN ----------------
    with tab1:
        with st.form("login_form"):

            username = st.text_input("Username")
            password = st.text_input("Password", type="password")

            submit = st.form_submit_button("Login")

            if submit:

                res = (
                    supabase.table("users")
                    .select("*")
                    .eq("username", username)
                    .eq("password", password)
                    .execute()
                )

                if len(res.data) > 0:
                    st.session_state.user = username
                    st.rerun()
                else:
                    st.error("Invalid credentials")


    # ---------------- REGISTER ----------------
    with tab2:
        with st.form("register_form"):

            new_user = st.text_input("New Username")
            new_pass = st.text_input("New Password", type="password")

            submit = st.form_submit_button("Create Account")

            if submit:

                supabase.table("users").insert({
                    "username": new_user,
                    "password": new_pass
                }).execute()

                st.success("Account created. Please login.")


# =========================================================
# SHOW LOGIN IF NOT AUTHENTICATED
# =========================================================
if st.session_state.user is None:
    login_page()
    st.stop()


# =========================================================
# MAIN APP
# =========================================================
username = st.session_state.user

st.sidebar.success(f"👋 Logged in as {username}")

if st.sidebar.button("Logout"):
    st.session_state.user = None
    st.rerun()


# =========================================================
# 👤 LOAD USER PROFILE FROM DATABASE
# =========================================================
profile = (
    supabase.table("users")
    .select("*")
    .eq("username", username)
    .execute()
    .data[0]
)


# =========================================================
# SIDEBAR PROFILE FORM
# =========================================================
st.sidebar.header("👤 Profile")

age = st.sidebar.number_input("Age", value=profile.get("age") or 25)
height = st.sidebar.number_input("Height (cm)", value=profile.get("height") or 170)
weight = st.sidebar.number_input("Weight (kg)", value=profile.get("weight") or 70)

activity = st.sidebar.selectbox(
    "Activity",
    ["Low", "Light", "Moderate", "High"]
)

goal = st.sidebar.selectbox(
    "Goal",
    ["Fat Loss", "Maintain", "Muscle Gain"]
)


# ---------------- SAVE PROFILE ----------------
if st.sidebar.button("Save Profile"):

    supabase.table("users").update({
        "age": age,
        "height": height,
        "weight": weight,
        "activity": activity,
        "goal": goal
    }).eq("username", username).execute()

    st.sidebar.success("Profile Saved")


# =========================================================
# BMI DISPLAY
# =========================================================
bmi, status, color = calculate_bmi(weight, height)

st.sidebar.divider()
st.sidebar.metric("BMI", bmi)

st.sidebar.markdown(
    f"<h4 style='color:{color}'>{status}</h4>",
    unsafe_allow_html=True
)

st.sidebar.progress(min(bmi / 40, 1.0))


# =========================================================
# CALORIE TARGET CALCULATION
# =========================================================
def calculate_targets():

    bmr = 10*weight + 6.25*height - 5*age + 5

    mult = {
        "Low":1.2,
        "Light":1.375,
        "Moderate":1.55,
        "High":1.725
    }[activity]

    tdee = bmr * mult

    if goal == "Fat Loss":
        calories = tdee - 500
    elif goal == "Muscle Gain":
        calories = tdee + 300
    else:
        calories = tdee

    protein = weight * 2
    fat = (0.25 * calories) / 9
    carbs = (calories - (protein*4 + fat*9)) / 4

    return int(calories), int(protein), int(carbs), int(fat)


target_cal, target_pro, target_carb, target_fat = calculate_targets()


# =========================================================
# DASHBOARD HEADER
# =========================================================
st.title("🥗 Calorie Tracker")

c1,c2,c3,c4 = st.columns(4)

c1.metric("Calories Target", target_cal)
c2.metric("Protein", target_pro)
c3.metric("Carbs", target_carb)
c4.metric("Fats", target_fat)


# =========================================================
# ADD MEAL SECTION
# =========================================================
st.subheader("Add Meal")

dish = st.selectbox("Dish", food_df["dish"])
qty = st.number_input("Servings", 1, 10, 1)


if st.button("Add Meal"):

    row = food_df[food_df["dish"] == dish].iloc[0]

    supabase.table("meals").insert({
        "username": username,
        "meal_date": str(date.today()),
        "meal_type": "General",
        "dish": dish,
        "qty": qty,
        "calories": row["calories"] * qty,
        "protein": row["protein"] * qty,
        "carbs": row["carbs"] * qty,
        "fats": row["fats"] * qty
    }).execute()

    st.success("Meal Added")


# =========================================================
# TODAY SUMMARY
# =========================================================
data = (
    supabase.table("meals")
    .select("*")
    .eq("username", username)
    .eq("meal_date", str(date.today()))
    .execute()
)

today_df = pd.DataFrame(data.data)

if not today_df.empty:

    st.subheader("Today's Meals")
    st.dataframe(today_df)

    total = today_df["calories"].sum()
    st.metric("Calories Consumed Today", int(total))
