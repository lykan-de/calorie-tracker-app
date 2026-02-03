# =========================================================
# 🥗 Calorie Tracker (Production Version)
# Streamlit + Supabase + Secrets
# =========================================================

import streamlit as st
import pandas as pd
from datetime import date
from supabase import create_client


# =========================================================
# PAGE CONFIG
# =========================================================
st.set_page_config(page_title="Calorie Tracker", layout="wide")


# =========================================================
# SESSION STATE INIT
# =========================================================
if "user" not in st.session_state:
    st.session_state.user = None


# =========================================================
# 🔐 LOAD SECRETS (SAFE METHOD)
# NEVER HARDCODE KEYS
# =========================================================
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


# =========================================================
# LOAD FOOD MASTER FROM DATABASE (cached)
# =========================================================
@st.cache_data
def load_food():
    res = supabase.table("foods").select("*").execute()
    return pd.DataFrame(res.data)

food_df = load_food()


# =========================================================
# BMI FUNCTION
# =========================================================
def calculate_bmi(weight, height_cm):

    height_m = height_cm / 100
    bmi = weight / (height_m ** 2)

    if bmi < 18.5:
        return bmi, "Underweight", "orange"
    elif bmi < 25:
        return bmi, "Normal", "green"
    elif bmi < 30:
        return bmi, "Overweight", "orange"
    else:
        return bmi, "Obese", "red"


# =========================================================
# LOGIN / REGISTER PAGE
# =========================================================
def login_page():

    st.title("🔐 Login")

    tab1, tab2 = st.tabs(["Login", "Register"])


    # ---------------- LOGIN ----------------
    with tab1:
        with st.form("login_form"):

            u = st.text_input("Username")
            p = st.text_input("Password", type="password")

            submit = st.form_submit_button("Login")

            if submit:

                res = (
                    supabase.table("users")
                    .select("*")
                    .eq("username", u)
                    .eq("password", p)
                    .execute()
                )

                if len(res.data) > 0:
                    st.session_state.user = u
                    st.rerun()
                else:
                    st.error("Invalid credentials")


    # ---------------- REGISTER ----------------
    with tab2:
        with st.form("register_form"):

            u = st.text_input("New Username")
            p = st.text_input("New Password", type="password")

            submit = st.form_submit_button("Create Account")

            if submit:

                supabase.table("users").insert({
                    "username": u,
                    "password": p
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
# LOAD USER PROFILE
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
activity = st.sidebar.selectbox("Activity", ["Low","Light","Moderate","High"])
goal = st.sidebar.selectbox("Goal", ["Fat Loss","Maintain","Muscle Gain"])


# SAVE PROFILE
if st.sidebar.button("Save Profile"):

    supabase.table("users").update({
        "age": age,
        "height": height,
        "weight": weight,
        "activity": activity,
        "goal": goal
    }).eq("username", username).execute()

    st.sidebar.success("Saved")


# =========================================================
# BMI DISPLAY
# =========================================================
bmi, status, color = calculate_bmi(weight, height)

st.sidebar.divider()
st.sidebar.metric("BMI", round(bmi, 1))
st.sidebar.markdown(
    f"<h4 style='color:{color}'>{status}</h4>",
    unsafe_allow_html=True
)
st.sidebar.progress(min(bmi/40, 1))


# =========================================================
# CALORIE TARGET CALCULATION
# =========================================================
def calc_targets():

    bmr = 10*weight + 6.25*height - 5*age + 5
    mult = {"Low":1.2,"Light":1.375,"Moderate":1.55,"High":1.725}[activity]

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


target_cal, target_pro, target_carb, target_fat = calc_targets()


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
# ADD MEAL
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
res = (
    supabase.table("meals")
    .select("*")
    .eq("username", username)
    .eq("meal_date", str(date.today()))
    .execute()
)

today_df = pd.DataFrame(res.data)

if not today_df.empty:

    st.subheader("Today's Meals")
    st.dataframe(today_df)

    total_cal = today_df["calories"].sum()
    st.metric("Calories Consumed Today", int(total_cal))
