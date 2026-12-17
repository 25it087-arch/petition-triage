import os
from datetime import datetime

import pandas as pd
import streamlit as st
from pipeline import PetitionTriage

st.set_page_config(page_title="Petition Triage", page_icon="📮", layout="wide")

DEPTS = ["water", "roads", "electricity", "sanitation", "health", "police"]
LOG = "data/decisions.csv"
SAMPLES = {
    "English": "Respected Sir/Madam, the street light is not working in Adyar. Kindly look into this when possible.",
    "Tamil": "தாம்பரம் ல தெரு விளக்கு எரியவில்லை, கவனிங்க.",
    "Tanglish": "Velachery la oru vaaramaa kuppai edukkala, pls check pannunga",
    "Urgent": "Electric wire is hanging from the pole near the school. Dangerous for children, please act immediately.",
    "Unclear": "Please help me sir",
}
COLORS = {"high": "red", "medium": "orange", "low": "green"}


@st.cache_resource
def load():
    return PetitionTriage()


triage = load()


def set_text(t):
    st.session_state.text = t


def save_decision(text, r, final):
    row = pd.DataFrame([{
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "petition": text,
        "predicted": r["department"],
        "final": final,
        "urgency": r["urgency"],
        "action": "approved" if final == r["department"] else "rerouted",
    }])
    os.makedirs("data", exist_ok=True)
    row.to_csv(LOG, mode="a", header=not os.path.exists(LOG), index=False, encoding="utf-8")


if "text" not in st.session_state:
    st.session_state.text = SAMPLES["English"]

st.title("📮 Petition Triage Engine")
st.caption("HackNorth: Polar Edition · department, urgency, summary and duplicate detection")

tab1, tab2 = st.tabs(["Analyse petition", "Clerk dashboard"])

with tab1:
    st.write("Try a sample:")
    cols = st.columns(len(SAMPLES))
    for c, (name, txt) in zip(cols, SAMPLES.items()):
        c.button(name, on_click=set_text, args=(txt,), use_container_width=True)

    st.text_area("Citizen petition", key="text", height=120)

    if st.button("Analyse", type="primary") and st.session_state.text.strip():
        st.session_state.result = triage.predict(st.session_state.text)
        st.session_state.result_text = st.session_state.text

    r = st.session_state.get("result")
    if r:
        if r["needs_review"]:
            st.warning("Unclear complaint → Needs manual review")
        c1, c2, c3 = st.columns(3)
        c1.metric("Department", r["department"].title())
        c2.metric("Confidence", f"{r['dept_confidence']:.0%}")
        c3.markdown("**Urgency**")
        c3.markdown(f"## :{COLORS[r['urgency']]}[{r['urgency'].upper()}]")
        st.info(f"**Why:** {r['urgency_reason']}")
        st.write(f"**Summary:** {r['summary']}")

        st.subheader("Possible duplicates")
        if r["duplicates"]:
            for d in r["duplicates"]:
                st.write(f"- ({d['similarity']:.0%}) {d['text']}")
        else:
            st.write("No similar earlier petitions found.")

        st.subheader("Clerk decision")
        d1, d2 = st.columns([2, 1])
        final = d1.selectbox("Send to department", DEPTS, index=DEPTS.index(r["department"]))
        d2.write("")
        d2.write("")
        if d2.button("Approve / Reroute"):
            save_decision(st.session_state.result_text, r, final)
            st.success(f"Saved: routed to {final}")

with tab2:
    st.subheader("Earlier petitions")
    df = pd.read_csv("data/train.csv", encoding="utf-8")
    f1, f2, f3 = st.columns(3)
    dsel = f1.multiselect("Department", DEPTS)
    usel = f2.multiselect("Urgency", ["high", "medium", "low"])
    lsel = f3.multiselect("Language", ["en", "ta", "tg"])
    if dsel:
        df = df[df["department"].isin(dsel)]
    if usel:
        df = df[df["urgency"].isin(usel)]
    if lsel:
        df = df[df["language"].isin(lsel)]
    st.caption(f"{len(df)} petitions")
    st.dataframe(df[["id", "text", "department", "urgency", "language"]], use_container_width=True, height=300)

    st.subheader("Clerk decisions (this session and before)")
    if os.path.exists(LOG):
        st.dataframe(pd.read_csv(LOG, encoding="utf-8"), use_container_width=True)
    else:
        st.write("No decisions saved yet. Use Approve / Reroute in the first tab.")