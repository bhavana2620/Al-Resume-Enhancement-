import streamlit as st
st.set_page_config(page_title=" Sample Project ", layout="centered")
import streamlit as st
import sqlite3
import hashlib
import pandas as pd
import google.generativeai as genai

# =================================================
# CONFIG
# =================================================
st.set_page_config(
    page_title="AI Resume Section Generator",
    layout="centered"
)

# 🔴 Add your Gemini API key
genai.configure(api_key="AIzaSyBT1tewJ_ABpZznYf8d9z5mOU_7AGeoQGc")
model = genai.GenerativeModel("gemini-2.5-flash")

# =================================================
# DATABASE FUNCTIONS
# =================================================
def get_db():
    return sqlite3.connect("users.db", check_same_thread=False)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT
        )
    """)

    # Default admin
    cur.execute("SELECT * FROM users WHERE username='admin'")
    if cur.fetchone() is None:
        cur.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("admin", hash_password("admin123"), "admin")
        )

    conn.commit()
    conn.close()

def register_user(username, password):
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO users VALUES (NULL, ?, ?, ?)",
            (username, hash_password(password), "user")
        )
        conn.commit()
        return True
    except:
        return False
    finally:
        conn.close()

def login_user(username, password):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT username, role FROM users WHERE username=? AND password=?",
        (username, hash_password(password))
    )
    user = cur.fetchone()
    conn.close()
    return user

def get_all_users():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, username, role FROM users")
    users = cur.fetchall()
    conn.close()
    return users

# =================================================
# INIT
# =================================================
init_db()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# =================================================
# 🔐 AUTH SECTION
# =================================================
if not st.session_state.logged_in:

    st.title("🔐 Login / Register")

    tab1, tab2 = st.tabs(["Login", "Register"])

    # LOGIN
    with tab1:
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Login"):
            user = login_user(username, password)
            if user:
                st.session_state.logged_in = True
                st.session_state.username = user[0]
                st.session_state.role = user[1]
                st.success("Login successful")
                st.rerun()
            else:
                st.error("Invalid credentials")

    # REGISTER
    with tab2:
        new_user = st.text_input("New Username")
        new_pass = st.text_input("New Password", type="password")

        if st.button("Register"):
            if register_user(new_user, new_pass):
                st.success("Registered successfully! Login now.")
            else:
                st.error("Username already exists")

# =================================================
# 🧠 MAIN APP
# =================================================
else:

    # ---------------- SIDEBAR ----------------
    st.sidebar.success(f"👤 {st.session_state.username}")
    st.sidebar.write(f"Role: {st.session_state.role}")

    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.rerun()

    # ---------------- ADMIN PANEL ----------------
    if st.session_state.role == "admin":
        st.sidebar.markdown("### 👑 Admin Panel")
        if st.sidebar.button("View Users"):
            users = get_all_users()
            df = pd.DataFrame(users, columns=["ID", "Username", "Role"])
            st.subheader("📋 Registered Users")
            st.dataframe(df)

    # =================================================
    # 📄 RESUME SECTION GENERATOR
    # =================================================
    st.title("📄 AI Resume Section Generator")

    st.markdown("""
Paste a **Job Description**, and the AI will generate:

✅ Keywords  
✅ Skills  
✅ Certifications  
✅ Projects  
""")

    job_desc = st.text_area("📌 Paste Job Description", height=250)

    if st.button("🚀 Generate Resume Sections"):

        if not job_desc.strip():
            st.warning("Please enter job description")
        else:
            with st.spinner("Analyzing..."):

                prompt = f"""
You are an expert resume optimizer.

Analyze this job description and give:

1. Important Keywords
2. Recommended Skills
3. Certifications
4. Projects to include in resume

Format clearly.

Job Description:
{job_desc}
"""

                try:
                    response = model.generate_content(prompt)
                    result = response.text.strip()

                    st.subheader("📊 AI Output")
                    st.text_area("Result", result, height=400)

                    st.download_button("📥 Download Output", result)

                except Exception as e:
                    st.error(f"Error: {e}")