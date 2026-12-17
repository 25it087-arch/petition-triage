import streamlit as st
from pipeline import PetitionTriage

st.set_page_config(page_title="Petition Triage", page_icon="📮", layout="wide")


@st.cache_resource
def load():
    return PetitionTriage()


triage = load()

st.title("📮 Petition Triage Engine")
st.caption("HackNorth: Polar Edition · department, urgency, summary and duplicate detection")

text = st.text_area(
    "Citizen petition",
    "Water pipe burst near the bus stop. Road is flooded.",
    height=120,
)

if st.button("Analyse", type="primary") and text.strip():
    r = triage.predict(text)
    if r["needs_review"]:
        st.warning("Unclear complaint → Needs manual review")
    c1, c2, c3 = st.columns(3)
    c1.metric("Department", r["department"].title())
    c2.metric("Urgency", r["urgency"].upper())
    c3.metric("Confidence", f"{r['dept_confidence']:.0%}")
    st.info(f"**Why:** {r['urgency_reason']}")
    st.write(f"**Summary:** {r['summary']}")
    st.subheader("Possible duplicates")
    if r["duplicates"]:
        for d in r["duplicates"]:
            st.write(f"- ({d['similarity']:.0%}) {d['text']}")
    else:
        st.write("No similar earlier petitions found.")