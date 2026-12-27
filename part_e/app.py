import json
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mock_llm import FALLBACK, REFUSAL
from part_e.guards import guard
from part_e.rag import build_chunks, retrieve


@st.cache_resource
def load_store():
    import pandas as pd

    articles = pd.read_csv(ROOT / "data/kb_articles.csv")
    chunks = build_chunks(articles, "article")

    with open(ROOT / "part_e/outputs/rag_choice.json") as f:
        choice = json.load(f)

    return chunks, choice


st.title("Airtel Care and Retention Desk")

if "history" not in st.session_state:
    st.session_state.history = []

chunks, choice = load_store()

question = st.text_input("Ask the care desk", key="question")

if st.button("Ask", key="ask"):
    decision = guard(question)

    if decision != "allow":
        outcome = f"Blocked: {decision}"
        st.warning(outcome)
    else:
        answer, similarity, selected = retrieve(
            question, chunks, choice["k"], choice["threshold"]
        )

        if answer in (FALLBACK, REFUSAL):
            outcome = answer
            st.error(answer)
        else:
            outcome = answer
            st.success(answer)

    st.session_state.history.append({
        "question": question,
        "outcome": outcome
    })

st.sidebar.markdown("## Conversation history")

for item in st.session_state.history:
    st.sidebar.markdown(f"**Question:** {item['question']}")
    st.sidebar.markdown(f"**Outcome:** {item['outcome']}")
    st.sidebar.divider()
