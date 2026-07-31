import json
from pathlib import Path

import gspread
import pandas as pd
import streamlit as st
from google.oauth2 import service_account

from chart import render_course_distribution

st.set_page_config(page_title="Student Dashboard", page_icon="🎓", layout="wide")

st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(to right, #eef2ff, #f8fbff);
    }
    h1 {
        text-align: center;
        color: #1e3a8a;
        font-weight: bold;
    }
    div[data-testid="stForm"] {
        background: white;
        padding: 30px;
        border-radius: 15px;
        box-shadow: 0px 5px 15px rgba(0,0,0,0.15);
        border: 1px solid #ddd;
    }
    .stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] {
        border-radius: 8px;
    }
    .stButton > button {
        width: 100%;
        background: #2563eb;
        color: white;
        border: none;
        border-radius: 10px;
        height: 50px;
        font-size: 18px;
        font-weight: bold;
    }
    .stButton > button:hover {
        background: #1d4ed8;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

EXPECTED_HEADERS = [
    "First Name",
    "Middle Name",
    "Last Name",
    "Phone",
    "Email",
    "Course",
    "Domain",
    "Remarks",
]
COURSE_OPTIONS = ["Python", "Java", "Data Analytics", "Full Stack"]


def get_default_credentials():
    default_path = Path(__file__).resolve().parent / "JSON File" / "bts-backend-project-2f8efa41c626.json"
    if default_path.exists():
        return json.loads(default_path.read_text(encoding="utf-8"))
    return None


def get_sheet_client(uploaded_json=None):
    credentials_info = None
    if uploaded_json is not None:
        credentials_info = json.loads(uploaded_json.getvalue().decode("utf-8"))
    else:
        credentials_info = get_default_credentials()

    if not credentials_info:
        raise FileNotFoundError(
            "No Google service account JSON was found. Upload a JSON file or place it in the JSON File folder."
        )

    credentials = service_account.Credentials.from_service_account_info(
        credentials_info,
        scopes=[
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ],
    )
    return gspread.authorize(credentials)


def open_student_sheet(uploaded_json=None):
    client = get_sheet_client(uploaded_json)
    try:
        spreadsheet = client.open("Student details")
    except gspread.exceptions.SpreadsheetNotFound:
        spreadsheet = client.create("Student details")

    worksheet = spreadsheet.sheet1
    values = worksheet.get_all_values()
    if not values:
        worksheet.append_row(EXPECTED_HEADERS)
    return worksheet


def get_student_data(uploaded_json=None):
    worksheet = open_student_sheet(uploaded_json)
    values = worksheet.get_all_values()

    if not values:
        return pd.DataFrame(columns=EXPECTED_HEADERS)

    if values[0] == EXPECTED_HEADERS:
        rows = values[1:]
    else:
        rows = values

    if not rows:
        return pd.DataFrame(columns=EXPECTED_HEADERS)

    normalized_rows = []
    for row in rows:
        if len(row) < len(EXPECTED_HEADERS):
            row = row + [""] * (len(EXPECTED_HEADERS) - len(row))
        elif len(row) > len(EXPECTED_HEADERS):
            row = row[: len(EXPECTED_HEADERS)]
        normalized_rows.append(row)

    return pd.DataFrame(normalized_rows, columns=EXPECTED_HEADERS)


def append_student(data, uploaded_json=None):
    worksheet = open_student_sheet(uploaded_json)
    worksheet.append_row(data)


st.title("🎓 Student Dashboard")
st.markdown("### Track student registrations from Google Sheets using gspread")

uploaded_json = st.sidebar.file_uploader("Upload Google Service Account JSON (optional)", type=["json"])
if uploaded_json is not None:
    st.sidebar.caption("Using the uploaded JSON for this session.")
else:
    st.sidebar.caption("Using the JSON file from the JSON File folder.")

with st.container():
    tab1, tab2 = st.tabs(["📝 Register Student", "📊 Dashboard"])

    with tab1:
        with st.form("student_form"):
            col1, col2 = st.columns(2)
            with col1:
                first_name = st.text_input("First Name *")
            with col2:
                last_name = st.text_input("Last Name *")

            middle_name = st.text_input("Middle Name")

            col3, col4 = st.columns(2)
            with col3:
                phone = st.text_input("Phone *")
            with col4:
                email = st.text_input("Email *")

            course = st.selectbox(
                "📘 Course Enrolling For",
                COURSE_OPTIONS,
                index=None,
                placeholder="Select Course",
            )

            domain = st.radio("💻 Domain", ["IT", "Non IT"], horizontal=True)
            remarks = st.text_area("📝 Remarks", max_chars=2000)

            submitted = st.form_submit_button("✅ Submit Registration")

            if submitted:
                error_message = None

                if not first_name.strip():
                    error_message = "First Name is required."
                elif not last_name.strip():
                    error_message = "Last Name is required."
                elif not phone.strip():
                    error_message = "Phone is required."
                elif not email.strip():
                    error_message = "Email is required."
                elif not course:
                    error_message = "Please select a course."

                if error_message:
                    st.error(f"⚠️ {error_message}")
                else:
                    try:
                        append_student(
                            [
                                first_name.strip(),
                                middle_name.strip(),
                                last_name.strip(),
                                phone.strip(),
                                email.strip(),
                                course,
                                domain,
                                remarks.strip(),
                            ],
                            uploaded_json,
                        )
                        st.success("Student details saved successfully!")
                        st.rerun()
                    except Exception as ex:
                        error_str = str(ex).lower()
                        
                        # Check for quota exceeded error
                        if "storage quota" in error_str or "quota" in error_str:
                            st.error("❌ Google Drive Storage Quota Exceeded!")
                            st.warning("""
                            **Your Google Drive is full.** Follow these steps:
                            1. Go to https://drive.google.com
                            2. Delete old files/folders to free up space
                            3. Empty Trash
                            4. Try submitting again
                            """)
                        # Check for permission errors
                        elif "403" in error_str or "permission" in error_str:
                            st.error("❌ Permission Error - Check JSON file & Google Account Access")
                            st.info("Make sure the service account has access to Google Sheets API")
                        else:
                            st.error("❌ Could not connect to Google Sheets. Please check the JSON file and permissions.")
                            st.error(f"Details: {ex}")

    with tab2:
        try:
            student_df = get_student_data(uploaded_json)
        except Exception as ex:
            error_str = str(ex).lower()
            
            # Check for quota exceeded error
            if "storage quota" in error_str or "quota" in error_str:
                st.error("❌ Google Drive Storage Quota Exceeded!")
                st.warning("""
                **Your Google Drive is full.** Follow these steps:
                1. Go to https://drive.google.com
                2. Delete old files/folders to free up space
                3. Empty Trash
                4. Try refreshing this page
                """)
            elif "403" in error_str or "permission" in error_str:
                st.error("❌ Permission Error - Check JSON file & Google Account Access")
            else:
                st.error("Could not read data from Google Sheets.")
                st.error(f"Details: {ex}")
            st.stop()

        if student_df.empty:
            st.info("No student registrations have been added yet.")
        else:
            student_df["Course"] = student_df["Course"].fillna("").astype(str).str.strip()
            counts = []
            for course in COURSE_OPTIONS:
                counts.append(int((student_df["Course"] == course).sum()))

            count_df = pd.DataFrame({"Course": COURSE_OPTIONS, "Students": counts})

            st.metric("Total Students", len(student_df))

            metric_cols = st.columns(4)
            for col, course, value in zip(metric_cols, COURSE_OPTIONS, counts):
                with col:
                    st.metric(course, value)

            st.subheader("Course-wise Distribution")
            render_course_distribution(count_df)

            st.subheader("Student Records")
            st.dataframe(student_df, use_container_width=True)