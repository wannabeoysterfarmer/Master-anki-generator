import base64
from pathlib import Path
import streamlit as st


@st.cache_data
def artwork():
    return base64.b64encode(Path(__file__).with_name("brain.png").read_bytes()).decode()


def header():
    st.html(Path(__file__).with_name("studio.css"))
    a,b = st.columns([3,1],vertical_alignment="center")
    with a:
        logo = base64.b64encode(b'''<svg xmlns="http://www.w3.org/2000/svg" width="43" height="43" viewBox="0 0 48 48">
        <rect x="5" y="6" width="32" height="34" rx="6" fill="#105141" transform="rotate(-17 21 23)"/>
        <rect x="9" y="7" width="33" height="35" rx="6" fill="#85d9b0" transform="rotate(-8 25 25)"/>
        <rect x="12" y="11" width="34" height="33" rx="6" fill="#08765f"/>
        <path fill="#fff" d="M19 36V19h4l6 6 6-6h4v17h-5V26l-5 5-5-5v10z"/></svg>''').decode()
        st.html(f"""<div class="brand"><img alt="" src="data:image/svg+xml;base64,{logo}">
        Master Anki Generator</div>""")
    with b:
        with st.popover("How it works",icon=":material/help_outline:"):
            st.markdown("**1 · Upload**  \nChoose a PDF you have permission to share with OpenAI.\n\n**2 · Customize**  \nPick pages, a learning mode and a card budget. Generation uses API credits.\n\n**3 · Review & export**  \nCheck each answer against the slides, edit or exclude cards, then import the downloaded .apkg into Anki.")
    if not st.session_state.get("lecture"):
        st.html(f"""<div class="intro"><div><h1>Turn lectures into<br><em>Anki flashcards.</em></h1>
        <div class="subtitle">Choose your slides, practice explaining concepts, and edit your cards before you export.</div></div>
        <img alt="Illustrated brain on a stack of study cards" src="data:image/png;base64,{artwork()}"></div>""")


def steps():
    stage = 3 if st.session_state.get("lecture") and st.session_state.get("cards") else 2 if st.session_state.get("lecture") else 1
    items = [f'<span class="{"active" if i<=stage else ""}"><b>{"✓" if i<stage else i}</b>{label}</span>'
             for i,label in enumerate(["Upload","Customize","Review & export"],1)]
    st.html('<div class="steps">' + '<i></i>'.join(items) + '</div>')
