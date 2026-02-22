import streamlit as st
import os
import pandas as pd
from io import BytesIO

from grading import (
    grade_level_1, grade_level_2, grade_level_3,
    grade_level_4, grade_level_5, LEVEL3_QUESTIONS
)
from database import (
    create_tables, add_team, get_team_by_name, verify_login,
    save_submission, replace_submission,
    get_all_submissions, get_attempt_count,
    get_leaderboard, update_submission_score,
    save_file_to_folder, get_submission_file
)

# --------------------------------------------------
# Page config
# --------------------------------------------------
st.set_page_config(page_title="Stranger Things — Analytics Heist", layout="wide")

# --------------------------------------------------
# Global CSS
# --------------------------------------------------
st.markdown("""
<style>
html, body, [data-testid="stAppViewContainer"] {
    background: radial-gradient(1200px 600px at 20% 0%, #120508, #05060a 60%);
    color: #f9fafb;
}
[data-testid="stAppViewContainer"] > .main { padding-top: 2rem; }

h1, h2, h3, h4 {
    color: #f9fafb;
    letter-spacing: .5px;
    text-shadow: 0 0 14px rgba(239,68,68,.35);
}
p, span, label { color: #d1d5db; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#05060a,#0a0c12);
    border-right: 1px solid #1f1f1f;
}
section[data-testid="stSidebar"] label {
    color: #e5e7eb !important;
    font-weight: 600;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(180deg,#16090c,#0b0507);
    color: #f9fafb;
    border: 1px solid #ef4444;
    border-radius: 10px;
    padding: 8px 18px;
    font-weight: 700;
    box-shadow: 0 0 12px rgba(239,68,68,.35);
    transition: .2s;
}
.stButton > button:hover {
    background: #ef4444;
    color: #05060a;
    box-shadow: 0 0 22px rgba(239,68,68,.8);
}
.stButton > button:disabled {
    background: #0b0d12;
    border: 1px solid #1f1f1f;
    color: #6b7280;
    box-shadow: none;
}

/* Inputs */
input, textarea {
    background: #05060a !important;
    color: #f9fafb !important;
    border: 1px solid #2a2a2a !important;
    border-radius: 10px !important;
}
input:focus, textarea:focus {
    border-color: #ef4444 !important;
    box-shadow: 0 0 0 1px #ef4444 !important;
}

/* File uploader */
section[data-testid="stFileUploader"] {
    background: #05060a;
    border: 1px dashed #ef4444;
    border-radius: 14px;
    padding: 18px;
}

/* Progress bar */
div[data-testid="stProgress"] > div > div {
    background: linear-gradient(90deg,#ef4444,#ff7a7a);
}

/* Mission cards */
.mission-card {
    background: linear-gradient(180deg,#0b0d12,#05060a);
    border: 1px solid #1f1f1f;
    border-radius: 16px;
    padding: 16px;
    min-height: 90px;
    margin-bottom: 8px;
}
.mission-open  { border-left: 4px solid #22c55e; }
.mission-locked { border-left: 4px solid #374151; opacity: .55; }
.mission-selected {
    border: 1px solid #ef4444;
    box-shadow: 0 0 22px rgba(239,68,68,.5);
}
.mission-banner {
    background: linear-gradient(90deg,#160505,#0b0e17 60%);
    border: 1px solid #2b1212;
    border-radius: 18px;
    padding: 22px;
    box-shadow: 0 0 35px rgba(255,45,45,.12);
    margin-bottom: 20px;
}
.badge { color: #ff6b6b; font-weight: 700; }

div[data-testid="stAlert"] {
    background: linear-gradient(90deg,#120508,#05060a);
    border: 1px solid #222833;
    color: #f9fafb;
}
div[data-testid="stDataFrame"] {
    background: #05060a;
    border: 1px solid #1f1f1f;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# DB + Session init
# --------------------------------------------------
create_tables()

if "team" not in st.session_state:
    st.session_state.team = None
if "selected_level" not in st.session_state:
    st.session_state.selected_level = 1
if "current_page" not in st.session_state:
    st.session_state.current_page = "🔐 Login"

# --------------------------------------------------
# Level config
# --------------------------------------------------
LEVELS = [1, 2, 3, 4, 5, 6]
MAX_ATTEMPTS = {1: 2, 2: 2, 3: 1, 4: 2, 5: 2, 6: 1}

LEVEL_TITLES = {
    1: "Perimeter Breach — Data Cleaning",
    2: "Financial KPI Recon",
    3: "Python Debugging",
    4: "Supplier Selection",
    5: "Forecasting & Model Choice",
    6: "Executive Presentation",
}

def is_unlocked(level, max_done):
    if level == 1:
        return True
    return max_done >= level - 1

def get_max_done(team_name):
    rows = get_all_submissions()
    team_rows = [r for r in rows if r[1] == team_name]
    return max([r[2] for r in team_rows], default=0)

# --------------------------------------------------
# Sidebar
# --------------------------------------------------
with st.sidebar:
    st.markdown("""
    <div style="font-size:22px;font-weight:800;color:#f9fafb;margin-bottom:4px;">🎮 Stranger Things</div>
    <div style="color:#ef4444;font-size:12px;letter-spacing:1px;">ANALYTICS HEIST</div>
    <hr style="border:0;border-top:1px solid #1f2933;margin:10px 0;">
    """, unsafe_allow_html=True)

    if st.session_state.team:
        st.markdown(f"""
        <div style="background:linear-gradient(145deg,#0b0f17,#141a24);padding:10px 12px;
        border-radius:10px;border:1px solid #1f2933;margin-bottom:12px;">
            <div style="font-size:12px;color:#9ca3af;">Logged in as</div>
            <div style="font-size:15px;color:#f9fafb;font-weight:700;">👤 {st.session_state.team["name"]}</div>
        </div>
        """, unsafe_allow_html=True)

    nav_options = ["🔐 Login", "🏠 Lobby", "🎯 Missions", "🛠 Organizer Panel"]
    current_idx = nav_options.index(st.session_state.current_page) if st.session_state.current_page in nav_options else 0
    selected_page = st.radio("🧭 Navigation", nav_options, index=current_idx)
    if selected_page != st.session_state.current_page:
        st.session_state.current_page = selected_page
        st.rerun()

    st.markdown("<hr style='border:0;border-top:1px solid #1f2933;'>", unsafe_allow_html=True)

    if st.session_state.team and st.session_state.current_page != "🎯 Missions":
        if st.button("🚀 Jump to Missions"):
            st.session_state.current_page = "🎯 Missions"
            st.rerun()

if st.session_state.get("go_mission"):
    st.session_state.current_page = "🎯 Missions"
    del st.session_state["go_mission"]

page = st.session_state.current_page


# ============================================================
# LOGIN PAGE
# ============================================================
if page == "🔐 Login":
    st.markdown("""
    <div style="background:linear-gradient(90deg,#140404,#090a10);border:1px solid #2b0f12;
    border-radius:16px;padding:18px 22px;margin-bottom:26px;box-shadow:0 0 30px rgba(255,59,59,.12);">
    <div style="font-size:13px;color:#ff6b6b;letter-spacing:1px;">MISSION BRIEFING</div>
    <div style="font-size:20px;font-weight:800;margin-top:6px;">Stranger Things — Analytics Heist</div>
    <div style="font-size:14px;color:#cbd5e1;margin-top:8px;">
    Form your team and enter a multi-round business analytics simulation.
    Each mission represents a real corporate decision problem.
    Your performance, accuracy and strategic thinking determine your final rank.
    </div>
    </div>
    """, unsafe_allow_html=True)

    st.header("🔐 Team Login")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Register")
        new_team = st.text_input("Team name", key="reg_name")
        new_pass = st.text_input("Create password", type="password", key="reg_pass")
        new_pass2 = st.text_input("Confirm password", type="password", key="reg_pass2")
        if st.button("Register Team"):
            if new_team.strip() == "":
                st.error("Enter a team name.")
            elif len(new_pass) < 4:
                st.error("Password must be at least 4 characters.")
            elif new_pass != new_pass2:
                st.error("Passwords do not match.")
            else:
                ok, err = add_team(new_team.strip(), new_pass)
                if ok:
                    st.success("✅ Registered! Now login.")
                else:
                    st.error(err)

    with col2:
        st.subheader("Login")
        login_name = st.text_input("Team name", key="login_name")
        login_pass = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login"):
            if login_name.strip() == "" or login_pass.strip() == "":
                st.error("Enter both team name and password.")
            else:
                team, err = verify_login(login_name.strip(), login_pass)
                if err:
                    st.error(err)
                else:
                    st.session_state.team = team
                    st.session_state.current_page = "🎯 Missions"
                    st.rerun()
    st.stop()


# ============================================================
# LOBBY
# ============================================================
if page == "🏠 Lobby":
    if st.session_state.team is None:
        st.warning("Please login first.")
        st.stop()

    max_done = get_max_done(st.session_state.team["name"])
    completed = len([l for l in LEVELS if l <= max_done])
    progress = min(completed / len(LEVELS), 1.0)

    st.markdown("## 🏠 Lobby")
    st.success(f"Logged in as: **{st.session_state.team['name']}**")

    st.markdown("### 🧭 Your Progress")
    st.progress(progress)
    next_lvl = next((l for l in LEVELS if l > max_done), "Complete!")
    st.caption(f"Next Mission: Level {next_lvl}")

    st.markdown("### 🗂 Mission Status")
    cols = st.columns(6)
    for i, lvl in enumerate(LEVELS):
        if lvl <= max_done:
            cols[i].success(f"✅ Level {lvl}")
        elif is_unlocked(lvl, max_done):
            cols[i].warning(f"🔓 Level {lvl}")
        else:
            cols[i].info(f"🔒 Level {lvl}")

    st.markdown("### 🚀 Mission Control")
    if st.button("Enter Mission Control"):
        st.session_state.current_page = "🎯 Missions"
        st.rerun()

    if st.button("Logout", key="lobby_logout"):
        st.session_state.team = None
        st.session_state.current_page = "🔐 Login"
        st.rerun()
    st.stop()


# ============================================================
# MISSIONS
# ============================================================
if page == "🎯 Missions":
    if st.session_state.team is None:
        st.warning("Please login first.")
        st.stop()

    team_id   = st.session_state.team["id"]
    team_name = st.session_state.team["name"]
    max_done  = get_max_done(team_name)

    st.success(f"👤 Logged in as **{team_name}**")

    st.markdown("""
    <div class="mission-banner">
    <h3 style="margin:0;">🎯 Mission Console</h3>
    <p style="margin:4px 0 0 0;color:#e5e7eb;">Complete each level to unlock the next mission.</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Mission selector tiles ──
    st.subheader("🎮 Select Mission")
    cols = st.columns(6)
    selected_level = st.session_state.selected_level

    for i, lvl in enumerate(LEVELS):
        unlocked = is_unlocked(lvl, max_done)
        done     = lvl <= max_done
        selected = (lvl == selected_level)

        card_cls = "mission-open" if unlocked else "mission-locked"
        if selected:
            card_cls += " mission-selected"

        status = "✅ Done" if done else ("🔓 Open" if unlocked else "🔒 Locked")

        with cols[i]:
            st.markdown(f"""
            <div class="mission-card {card_cls}">
                <div style="font-size:15px;font-weight:700;">Level {lvl}</div>
                <div style="font-size:12px;opacity:.8;margin-top:2px;">{status}</div>
            </div>
            """, unsafe_allow_html=True)

            if st.button(f"Open {lvl}", key=f"open_{lvl}", disabled=not unlocked):
                st.session_state.selected_level = lvl
                st.rerun()

    selected_level = st.session_state.selected_level

    if not is_unlocked(selected_level, max_done):
        st.warning("🔒 This mission is locked. Complete the previous level first.")
        st.stop()

    # ── Mission HUD banner ──
    def mission_hud(level, title, max_done):
        status = "UNLOCKED" if is_unlocked(level, max_done) else "LOCKED"
        st.markdown(f"""
        <div style="background:linear-gradient(120deg,#070707,#140b0b);border:1px solid #2a0f0f;
        border-left:6px solid #ef4444;padding:18px 20px;border-radius:16px;
        margin:14px 0 18px 0;box-shadow:0 0 35px rgba(239,68,68,.18);">
        <div style="font-size:12px;color:#f87171;letter-spacing:1.2px;">MISSION {level} • {status}</div>
        <div style="font-size:22px;font-weight:800;color:#f9fafb;margin-top:6px;">{title}</div>
        <div style="font-size:13px;color:#9ca3af;margin-top:6px;">Complete this mission to unlock the next operation.</div>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    # =====================================================
    # LEVEL 1 — Data Cleaning
    # =====================================================
    if selected_level == 1:
        mission_hud(1, LEVEL_TITLES[1], max_done)

        st.markdown("""
        **Your Mission:** Clean the employee dataset and submit your cleaned CSV.

        **Requirements:**
        - Remove duplicate IDs | Standardize departments | Fix invalid salaries
        - Correct missing values | Normalize dates (YYYY-MM-DD) | Clean phone numbers
        """)

        dataset_path = "./level1_employees_dirty.csv"
        if os.path.exists(dataset_path):
            with open(dataset_path, "rb") as f:
                st.download_button("⬇️ Download Level 1 Dataset", f,
                                   "level1_employees_dirty.csv", "text/csv")

        attempts = get_attempt_count(team_id, 1)
        max_att  = MAX_ATTEMPTS[1]
        st.info(f"Attempts: {attempts} / {max_att}")

        if attempts < max_att:
            uploaded = st.file_uploader("Upload your cleaned CSV", ["csv"], key="l1_upload")
            if uploaded and st.button("Submit Level 1"):
                file_bytes = uploaded.getvalue()
                save_file_to_folder(team_name, 1, uploaded.name, file_bytes)
                score, details = grade_level_1(file_bytes)
                save_submission(team_id, 1, uploaded.name, file_bytes, score)
                st.success("✅ Submission recorded successfully!")
                
                
                st.rerun()
        else:
            st.warning("⚠️ No attempts remaining for Level 1.")

        # Show past submissions


    # =====================================================
    # LEVEL 2 — Financial KPI
    # =====================================================
    elif selected_level == 2:
        mission_hud(2, LEVEL_TITLES[2], max_done)

        st.markdown("""
        **Your Mission:** Download the financial dataset and the submission template.
        Calculate the 4 KPIs, fill them into the Excel template, and upload it back.

        **Task:** Download the financial data and template. Calculate 8 financial metrics and submit.
        """)

        col1, col2 = st.columns(2)
        with col1:
            data_path = "./level2_financial_data.csv"
            if os.path.exists(data_path):
                with open(data_path, "rb") as f:
                    st.download_button("⬇️ Download Financial Data", f,
                                       "level2_financial_data.csv", "text/csv")
        with col2:
            tmpl_path = "./level2_kpi_template.xlsx"
            if os.path.exists(tmpl_path):
                with open(tmpl_path, "rb") as f:
                    st.download_button("⬇️ Download Answer Template", f,
                                       "level2_kpi_template.xlsx",
                                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

        attempts = get_attempt_count(team_id, 2)
        max_att  = MAX_ATTEMPTS[2]
        st.info(f"Attempts: {attempts} / {max_att}")

        if attempts < max_att:
            uploaded = st.file_uploader("Upload completed template (.xlsx or .csv)",
                                        ["xlsx", "csv"], key="l2_upload")
            if uploaded and st.button("Submit Level 2"):
                file_bytes = uploaded.getvalue()
                save_file_to_folder(team_name, 2, uploaded.name, file_bytes)
                score, details = grade_level_2(file_bytes, uploaded.name)
                save_submission(team_id, 2, uploaded.name, file_bytes, score)
                st.success("✅ Submission recorded successfully!")
                for k, v in details.items():
                    st.write(f"• **{k}**: {v}")
                
                st.rerun()
        else:
            st.warning("⚠️ No attempts remaining for Level 2.")



    # =====================================================
    # LEVEL 3 — Python Debugging
    # =====================================================
    elif selected_level == 3:
        mission_hud(3, LEVEL_TITLES[3], max_done)

        st.markdown("""
        **Task:** Fix the buggy Python code. Each question shows broken code and its expected output. Submit corrected code.
        """)

        attempts = get_attempt_count(team_id, 3)
        max_att  = MAX_ATTEMPTS[3]
        st.info(f"Attempts: {attempts} / {max_att}")

        if attempts < max_att:
            answers = []
            for q in LEVEL3_QUESTIONS:
                st.markdown(f"---\n### Question {q['id']}")
                st.markdown("**Buggy Code:**")
                st.code(q["buggy"], language="python")
                st.markdown(f"**Expected Output:** `{q['expected_output']}`")
                
                ans = st.text_area(f"Your corrected code for Q{q['id']}",
                                   key=f"l3_q{q['id']}", height=120)
                answers.append(ans)

            if st.button("Submit Level 3"):
                score, details = grade_level_3(answers)

                # Save answers as CSV for organizer
                rows = []
                for i, q in enumerate(LEVEL3_QUESTIONS):
                    rows.append({
                        "question": q["id"],
                        "buggy_code": q["buggy"],
                        "expected_output": q["expected_output"],
                        "submitted_code": answers[i],
                        "result": details[i]["result"]
                    })
                df_sub = pd.DataFrame(rows)
                buf = BytesIO()
                df_sub.to_csv(buf, index=False)
                file_bytes = buf.getvalue()

                save_file_to_folder(team_name, 3, "level3_answers.csv", file_bytes)
                save_submission(team_id, 3, "level3_answers.csv", file_bytes, score)

                st.success("✅ Submission recorded successfully!")
                for d in details:
                    st.write(f"Q{d['q']}: {d['result']}")
                
                st.rerun()
        else:
            st.warning("⚠️ No attempts remaining for Level 3.")



    # =====================================================
    # LEVEL 4 — Supplier Selection
    # =====================================================
    elif selected_level == 4:
        mission_hud(4, LEVEL_TITLES[4], max_done)

        st.markdown("""
        **Task:** Analyze supplier data and select the best option considering price, delivery, quality, and reliability.
        """)

        suppliers = pd.read_csv("./level4_suppliers.csv")
        st.dataframe(suppliers, use_container_width=True)

        

        attempts = get_attempt_count(team_id, 4)
        max_att  = MAX_ATTEMPTS[4]
        st.info(f"Attempts: {attempts} / {max_att}")

        if attempts < max_att:
            chosen = st.radio("Select your supplier:", suppliers["supplier"].tolist(), key="l4_radio")

            if st.button("Submit Level 4"):
                score, details = grade_level_4(chosen)

                df_sub = pd.DataFrame([{"chosen_supplier": chosen, "score": score}])
                buf = BytesIO()
                df_sub.to_csv(buf, index=False)
                file_bytes = buf.getvalue()

                save_file_to_folder(team_name, 4, "level4_answer.csv", file_bytes)
                replace_submission(team_id, 4, "level4_answer.csv", file_bytes, score)

                if score == 100:
                    st.success(f"✅ Correct! Supplier: {details.get('supplier', '')} Score: **100 / 100**")
                    st.balloons()
                else:
                    st.error(f"❌ Incorrect. Supplier: {details.get('supplier', '')} (Rank: {details.get('rank', 'Invalid')}) Score: **0 / 100**")
                st.rerun()
        else:
            st.warning("⚠️ No attempts remaining for Level 4.")



    # =====================================================
    # LEVEL 5 — Forecasting
    # =====================================================
    elif selected_level == 5:
        mission_hud(5, LEVEL_TITLES[5], max_done)

        st.markdown("""
        **Task:** Forecast sales for months 13-15 using the 12-month historical data. Choose and apply a forecasting model.

        """)

        forecast_df = pd.read_csv("./level5_forecast.csv")
        st.markdown("#### 📊 Sales Data (12 Months)")
        st.dataframe(forecast_df, use_container_width=True)

        attempts = get_attempt_count(team_id, 5)
        max_att  = MAX_ATTEMPTS[5]
        st.info(f"Attempts: {attempts} / {max_att}")

        if attempts < max_att:
            col1, col2, col3 = st.columns(3)
            with col1:
                m13 = st.number_input("Predicted Sales — Month 13", min_value=0.0, step=100.0, key="l5_m13")
            with col2:
                m14 = st.number_input("Predicted Sales — Month 14", min_value=0.0, step=100.0, key="l5_m14")
            with col3:
                m15 = st.number_input("Predicted Sales — Month 15", min_value=0.0, step=100.0, key="l5_m15")

            model = st.radio("Which model did you use?",
                             ["Linear Trend", "Moving Average", "Exponential Smoothing", "Other"],
                             key="l5_model")

            if st.button("Submit Level 5"):
                if m13 == 0 and m14 == 0 and m15 == 0:
                    st.error("Please enter your forecast values.")
                else:
                    score, details = grade_level_5(m13, m14, m15, model)

                    df_sub = pd.DataFrame([{
                        "month_13_pred": m13, "month_14_pred": m14, "month_15_pred": m15,
                        "model": model, "score": score
                    }])
                    buf = BytesIO()
                    df_sub.to_csv(buf, index=False)
                    file_bytes = buf.getvalue()

                    save_file_to_folder(team_name, 5, "level5_forecast.csv", file_bytes)
                    save_submission(team_id, 5, "level5_forecast.csv", file_bytes, score)

                    st.success("✅ Submission recorded successfully!")
                    for k, v in details.items():
                        st.write(f"• **{k}**: {v}")
                    
                    st.rerun()
        else:
            st.warning("⚠️ No attempts remaining for Level 5.")



    # =====================================================
    # LEVEL 6 — Executive Presentation
    # =====================================================
    elif selected_level == 6:
        mission_hud(6, LEVEL_TITLES[6], max_done)

        st.markdown("""
        **Task:** Prepare a strategic business presentation based on the case study.

        **Download:** Case study document below.

        **Your Presentation Must Include:**
        - Business performance analysis
        - Root cause analysis of challenges
        - Data-driven strategic recommendations
        - Implementation roadmap with priorities
        - Expected outcomes and success metrics

        **Format:** PowerPoint or PDF | **Slides:** 10-15 | **Presentation Time:** 10 minutes
        """)

        # Download case study
        case_study_path = "level6_case_study.txt"
        if os.path.exists(case_study_path):
            with open(case_study_path, "rb") as f:
                st.download_button(
                    "📥 Download Case Study",
                    f,
                    "TechVista_Case_Study.txt",
                    "text/plain"
                )

        st.divider()
        st.markdown("#### 📤 Upload Your Presentation")

        attempts = get_attempt_count(team_id, 6)
        max_att = MAX_ATTEMPTS[6]
        st.info(f"Attempts: {attempts} / {max_att}")

        if attempts < max_att:
            uploaded = st.file_uploader(
                "Upload your presentation (PowerPoint or PDF)",
                type=["pptx", "pdf"],
                key="level6_upload"
            )
            if uploaded and st.button("🚀 Submit Level 6", key="submit_level6"):
                file_bytes = uploaded.read()
                save_file_to_folder(team_name, 6, uploaded.name, file_bytes)
                save_submission(team_id, 6, uploaded.name, file_bytes, 0)
                st.success("✅ Presentation submitted successfully! It will be reviewed and scored by the organizers.")
                st.rerun()
        else:
            st.warning("⚠️ No attempts remaining for Level 6.")



# ============================================================
# ORGANIZER PANEL
# ============================================================
if page == "🛠 Organizer Panel":
    st.header("🛠 Organizer Panel")
    admin_key = st.text_input("Enter admin key", type="password")
    if admin_key != "admin123":
        st.stop()

    st.success("✅ Access granted")

    # ── Leaderboard ──
    st.subheader("🏆 Leaderboard")
    lb_rows = get_leaderboard()

    if not lb_rows:
        st.info("No submissions yet.")
    else:
        data = []
        for r in lb_rows:
            team, l1, l2, l3, l4, l5, l6 = r
            total = sum([l1 or 0, l2 or 0, l3 or 0, l4 or 0, l5 or 0, l6 or 0])
            data.append({
                "Team": team,
                "Level 1": l1 or 0,
                "Level 2": l2 or 0,
                "Level 3": l3 or 0,
                "Level 4": l4 or 0,
                "Level 5": l5 or 0,
                "Level 6 (PPT)": l6 or 0,
                "Total": total
            })
        df_lb = pd.DataFrame(data).sort_values("Total", ascending=False)
        df_lb.insert(0, "Rank", range(1, len(df_lb)+1))
        st.dataframe(df_lb, use_container_width=True)
        st.download_button("⬇️ Download Leaderboard CSV",
                           df_lb.to_csv(index=False).encode("utf-8"),
                           "stranger_things_leaderboard.csv", "text/csv")

    # ── Manual scoring — Level 6 ──
    st.divider()
    st.subheader("📝 Manual Scoring — Level 6 (Presentations)")
    all_subs = get_all_submissions()
    l6_subs  = [r for r in all_subs if r[2] == 6]

    if not l6_subs:
        st.info("No Level 6 submissions yet.")
    else:
        for r in l6_subs:
            sub_id, team, level, file_name, score, submitted_at = r
            c1, c2, c3 = st.columns([4, 1, 1])
            with c1:
                st.write(f"**{team}** | File: {file_name} | Submitted: {submitted_at}")
            with c2:
                new_score = st.number_input("Score", 0, 100, int(score or 0), key=f"score_{sub_id}")
            with c3:
                if st.button("💾 Save", key=f"save_{sub_id}"):
                    update_submission_score(sub_id, new_score)
                    st.success("Saved!")
                    st.rerun()

    # ── All submissions with downloads ──
    st.divider()
    st.subheader("📄 All Submissions with Downloads")

    if not all_subs:
        st.info("No submissions yet.")
    else:
        teams = {}
        for r in all_subs:
            sub_id, team, level, file_name, score, submitted_at = r
            if team not in teams:
                teams[team] = []
            teams[team].append({
                "id": sub_id,
                "level": level,
                "file": file_name,
                "score": score,
                "time": submitted_at
            })
        
        for team_name, submissions in teams.items():
            with st.expander(f"📁 **{team_name}** — {len(submissions)} submissions"):
                for sub in submissions:
                    col1, col2, col3 = st.columns([3, 2, 1])
                    
                    with col1:
                        st.write(f"**Level {sub['level']}** — {sub['file']}")
                    
                    with col2:
                        st.write(f"Score: **{sub['score']}** | {sub['time'][:16]}")
                    
                    with col3:
                        file_data = get_submission_file(sub['id'])
                        if file_data:
                            file_name, file_bytes = file_data
                            st.download_button(
                                "⬇️ Download",
                                data=file_bytes,
                                file_name=f"{team_name}_L{sub['level']}_{file_name}",
                                key=f"dl_{sub['id']}"
                            )
