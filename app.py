import os
import re
import pandas as pd
import streamlit as st
import plotly.express as px
from database import init_db, add_complaint, get_complaints, get_complaint, update_status
from agents.complaint_agents import ComplaintAgentSystem
from ml.analytics import department_summary, daily_counts, simple_forecast
from config import UPLOAD_DIR
from email_service import (
    email_enabled,
    send_complaint_to_government,
    send_submission_confirmation,
    send_resolution_email,
)

st.set_page_config(page_title="AI Smart City", page_icon="🏙️", layout="wide")
os.makedirs(UPLOAD_DIR, exist_ok=True)
init_db()
agents = ComplaintAgentSystem()

st.title("🏙️ AI Smart City Complaint Management")
st.caption("AI/ML + Multi-Agent Complaint Processing + Email Notifications + Predictive Analytics")

with st.sidebar:
    st.header("Navigation")
    page = st.radio("Select module", [
        "Dashboard", "Citizen Complaint", "AI Agent Monitor",
        "GIS Map", "ML Analytics", "Complaint Management"
    ])
    st.divider()
    st.caption("📧 Email: " + ("Configured" if email_enabled() else "Not configured"))

if page == "Dashboard":
    df = get_complaints()
    total = len(df)
    pending = int((df["status"].isin(["Submitted", "In Progress"])).sum()) if not df.empty else 0
    resolved = int((df["status"] == "Resolved").sum()) if not df.empty else 0
    high = int(df["priority"].isin(["High", "Critical"]).sum()) if not df.empty else 0
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Complaints", total)
    c2.metric("Pending", pending)
    c3.metric("Resolved", resolved)
    c4.metric("High/Critical", high)
    if not df.empty:
        left, right = st.columns(2)
        with left:
            st.plotly_chart(px.pie(df, names="category", title="Complaints by Category"), use_container_width=True)
        with right:
            summary = department_summary(df)
            st.plotly_chart(px.bar(summary, x="department", y="complaints", title="Department Workload"), use_container_width=True)
        st.subheader("Latest Complaints")
        st.dataframe(df.head(10), use_container_width=True)

elif page == "Citizen Complaint":
    st.header("📝 Register Citizen Complaint")
    with st.form("complaint_form"):
        name = st.text_input("Citizen Name")
        email = st.text_input("Citizen Email *", placeholder="citizen@example.com")
        phone = st.text_input("Phone")
        description = st.text_area("Describe the complaint *", height=150)
        image = st.file_uploader("Upload issue image", type=["jpg", "jpeg", "png"])
        col1, col2 = st.columns(2)
        lat = col1.number_input("Latitude", value=17.6868, format="%.6f")
        lon = col2.number_input("Longitude", value=83.2185, format="%.6f")
        send_emails = st.checkbox("Send complaint and confirmation emails", value=True)
        submit = st.form_submit_button("🤖 Analyze & Submit")

    if submit:
        if not name.strip() or not description.strip():
            st.error("Please enter citizen name and complaint description.")
        elif not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()):
            st.error("Please enter a valid citizen email address.")
        else:
            result = agents.process(description)
            image_path = None
            if image:
                safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", image.name)
                image_path = os.path.join(UPLOAD_DIR, safe_name)
                with open(image_path, "wb") as f:
                    f.write(image.getbuffer())

            complaint_id = add_complaint({
                "citizen_name": name, "phone": phone, "email": email.strip(),
                "description": description, "category": result["category"],
                "priority": result["priority"], "department": result["department"],
                "latitude": lat, "longitude": lon, "image_path": image_path,
                "ai_response": result["response"],
            })
            complaint = get_complaint(complaint_id)
            st.success(f"Complaint submitted successfully. Complaint ID: {complaint_id}")
            a, b, c = st.columns(3)
            a.metric("Category", result["category"])
            b.metric("Priority", result["priority"])
            c.metric("AI Confidence", result["confidence"])
            st.info(f"Assigned Department: {result['department']}")
            st.write(result["response"])

            if send_emails:
                if not email_enabled():
                    st.warning("Email is not configured. See README.md for Gmail setup.")
                else:
                    ok1, msg1 = send_complaint_to_government(complaint, image_path)
                    ok2, msg2 = send_submission_confirmation(complaint, image_path)
                    if ok1:
                        st.success("📧 Complaint email with image sent to government.")
                    else:
                        st.error(msg1)
                    if ok2:
                        st.success("📧 Confirmation email sent to citizen.")
                    else:
                        st.error(msg2)

elif page == "AI Agent Monitor":
    st.header("🤖 Multi-Agent AI Workflow")
    description = st.text_area("Enter a sample complaint for agent testing", "There is a large pothole near the hospital and it is dangerous.")
    if st.button("Run All Agents"):
        result = agents.process(description)
        cols = st.columns(4)
        labels = [("Classification", result["category"]), ("Priority", result["priority"]), ("Routing", result["department"]), ("Response", result["response"])]
        for col, (title, value) in zip(cols, labels):
            with col:
                st.subheader(title)
                st.write(value)
        st.json(result)

elif page == "GIS Map":
    st.header("🗺️ Complaint GIS Map")
    df = get_complaints()
    if df.empty:
        st.info("No complaints available for mapping.")
    else:
        map_df = df.dropna(subset=["latitude", "longitude"]).copy()
        if map_df.empty:
            st.info("No complaint coordinates available.")
        else:
            st.map(map_df[["latitude", "longitude"]], zoom=11)
            st.dataframe(map_df[["id", "category", "priority", "status", "department", "latitude", "longitude"]], use_container_width=True)

elif page == "ML Analytics":
    st.header("📊 Predictive Analytics")
    df = get_complaints()
    if df.empty:
        st.info("Submit complaints first to generate analytics.")
    else:
        daily = daily_counts(df)
        if not daily.empty:
            st.plotly_chart(px.line(daily, x="date", y="complaints", markers=True, title="Historical Complaint Trend"), use_container_width=True)
        forecast = simple_forecast(df, 7)
        if not forecast.empty:
            st.subheader("7-Day Complaint Forecast")
            st.dataframe(forecast, use_container_width=True)
            st.plotly_chart(px.line(forecast, x="date", y="forecast", markers=True, title="Forecast"), use_container_width=True)
        st.subheader("Category Analytics")
        cat = df.groupby("category").size().reset_index(name="complaints")
        st.plotly_chart(px.bar(cat, x="category", y="complaints"), use_container_width=True)

elif page == "Complaint Management":
    st.header("📋 Government Complaint Management")
    df = get_complaints()
    if df.empty:
        st.info("No complaints yet.")
    else:
        display_cols = [c for c in ["id", "citizen_name", "email", "category", "priority", "department", "status", "description", "created_at", "resolution_message"] if c in df.columns]
        st.dataframe(df[display_cols], use_container_width=True)
        selected = st.selectbox("Select Complaint ID", df["id"].tolist())
        complaint = get_complaint(int(selected))
        if complaint:
            st.subheader(f"Complaint #{selected}")
            st.write(f"**Citizen:** {complaint['citizen_name']} | **Email:** {complaint['email']}")
            st.write(f"**Category:** {complaint['category']} | **Priority:** {complaint['priority']} | **Department:** {complaint['department']}")
            st.write(f"**Description:** {complaint['description']}")
            if complaint.get("image_path") and os.path.isfile(complaint["image_path"]):
                st.image(complaint["image_path"], caption="Citizen uploaded image", width=450)

            status = st.selectbox("New Status", ["Submitted", "In Progress", "Resolved", "Rejected"], index=["Submitted", "In Progress", "Resolved", "Rejected"].index(complaint["status"]) if complaint["status"] in ["Submitted", "In Progress", "Resolved", "Rejected"] else 0)
            resolution = st.text_area("Resolution message (required when resolving)", value=complaint.get("resolution_message") or "", placeholder="Example: The damaged streetlight has been repaired.")

            if st.button("💾 Update Complaint"):
                if status == "Resolved" and not resolution.strip():
                    st.error("Please enter a resolution message before resolving the complaint.")
                else:
                    previous_status = complaint["status"]
                    update_status(int(selected), status, resolution.strip() if status == "Resolved" else complaint.get("resolution_message", ""))
                    st.success(f"Complaint #{selected} updated to {status}.")
                    if status == "Resolved" and previous_status != "Resolved":
                        updated = get_complaint(int(selected))
                        if not email_enabled():
                            st.warning("Complaint resolved, but email is not configured. See README.md.")
                        else:
                            ok, msg = send_resolution_email(updated, resolution.strip())
                            if ok:
                                st.success("📧 Resolution message sent to the citizen's email.")
                            else:
                                st.error(msg)
                    st.rerun()
