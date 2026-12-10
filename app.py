"""Job Helper - the screen.

    streamlit run app.py

Like run.py, this file only does input and output. All the thinking is
in jobhelper/engine.py.
"""

from pathlib import Path

import streamlit as st

from jobhelper import engine
from jobhelper.model_client import ApiError, load_dotenv, make_client

HERE = Path(__file__).resolve().parent
load_dotenv(str(HERE / ".env"))

st.set_page_config(page_title="Job Helper", page_icon="*", layout="wide")
st.title("Job Helper")
st.caption(
    "Paste a job posting and your CV. Every skill the posting asks for, "
    "whether your CV proves it, and the quote that proves it."
)

default_cv = ""
cv_file = HERE / "cv.txt"
if cv_file.exists():
    default_cv = cv_file.read_text(encoding="utf-8")

left, right = st.columns(2)
with left:
    posting = st.text_area("Job posting", height=320, placeholder="Paste the posting here")
with right:
    cv = st.text_area("Your CV", value=default_cv, height=320)

if st.button("Check the match", type="primary"):
    if not posting.strip() or not cv.strip():
        st.error("Both boxes need text.")
        st.stop()

    template = (HERE / "prompts" / "extract_v1.txt").read_text(encoding="utf-8")

    try:
        with st.spinner("Reading the posting..."):
            result = engine.analyse(posting, cv, make_client(), template)
    except engine.InvalidModelOutputError as err:
        st.error("The model broke the output format twice in a row.")
        st.code(str(err))
        st.stop()
    except ApiError as err:
        st.error(str(err))
        st.stop()

    for warning in result["warnings"]:
        st.warning(warning)

    if result["score"] is None:
        st.info("This posting has no required skills, so there is no match score.")
    else:
        st.metric(
            "Match score",
            f"{result['score']} / 100",
            f"{result['required_found']} of {result['required_total']} required skills",
        )

    if result["invented_quotes"]:
        st.error(
            f"The model invented {result['invented_quotes']} quote(s). "
            "Those skills are counted as missing."
        )

    for title, level in (("Required", "required"), ("Nice to have", "nice_to_have")):
        rows = [s for s in result["skills"] if s["level"] == level]
        st.subheader(f"{title} ({sum(1 for r in rows if r['found'])} of {len(rows)})")
        if not rows:
            st.write("none")
            continue
        for row in rows:
            if row["found"]:
                st.markdown(f"**YES - {row['skill']}**")
                st.caption(f"proof from your CV: {row['evidence']}")
            elif row["evidence_ok"] is False:
                st.markdown(f"**NO - {row['skill']}**")
                st.caption("the model quoted something that is not in your CV")
            else:
                st.markdown(f"**NO - {row['skill']}**")
