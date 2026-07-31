import pandas as pd
import plotly.express as px
import streamlit as st


def render_course_distribution(count_df):
    chart_data = count_df.copy()
    if not {"Course", "Students"}.issubset(chart_data.columns):
        st.warning("Expected columns: Course and Students")
        return

    bar_fig = px.bar(
        chart_data,
        x="Course",
        y="Students",
        title="Course-wise Students (Bar Chart)",
        color="Course",
    )

    pie_fig = px.pie(
        chart_data,
        names="Course",
        values="Students",
        title="Course-wise Students (Pie Chart)",
        hole=0.3,
    )

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(bar_fig, use_container_width=True)
    with col2:
        st.plotly_chart(pie_fig, use_container_width=True)


# Example usage (optional, for reference)
if __name__ == "__main__":
    sample_df = pd.DataFrame(
        {
            "Course": ["Python", "Java", "Data Analytics", "Full Stack"],
            "Students": [20, 15, 10, 5],
        }
    )
    render_course_distribution(sample_df)
