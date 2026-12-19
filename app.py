import hashlib
import os
from pathlib import Path

import pymupdf
import streamlit as st
from openai import OpenAI

from engine import MODES, checked, evidence, generate, render, unique
from exporter import package

st.set_page_config(page_title="Master Anki Generator", page_icon="📚", layout="wide")
state = st.session_state


def setting(name, default=""):
    if os.getenv(name):
        return os.environ[name]
    try:
        return st.secrets.get(name, default)
    except FileNotFoundError:
        return default


def select(pages, include):
    for n in pages:
        if include:
            state.selected.add(n)
        else:
            state.selected.discard(n)
        state[f"page_{state.digest}_{n}"] = include


def review(doc, title, client, model):
    cards = state.cards
    st.subheader("Review your cards")
    st.caption("Check answers against the cited slides. Save edits before switching cards.")
    i = st.selectbox("Choose a card", range(len(cards)),
                     format_func=lambda j: f"{j+1}. {cards[j].kind} · {cards[j].question[:80]}",
                     key=f"pick_{state.version}")
    card = cards[i]
    with st.container(border=True):
        st.caption(f"{card.concept}  /  PDF pages {card.pages}")
        st.subheader(card.question)
        with st.expander("Reveal answer and check your reasoning", expanded=True):
            st.write(card.answer)
            st.write(card.explanation)
            for point in card.checklist:
                st.write("• " + point)
        with st.expander("Source pages"):
            for n in card.pages:
                st.image(render(doc, n, 960), caption=f"Page {n}")
        with st.expander("Edit card"):
            with st.form(f"edit_{state.version}_{i}"):
                q = st.text_area("Question", card.question)
                a = st.text_area("Answer", card.answer)
                e = st.text_area("Explanation", card.explanation)
                points = st.text_area("Self-check, one point per line", "\n".join(card.checklist))
                if st.form_submit_button("Save changes"):
                    if q.strip() and a.strip() and points.strip():
                        cards[i] = card.model_copy(update=dict(question=q.strip(), answer=a.strip(),
                            explanation=e, checklist=[p.strip() for p in points.splitlines() if p.strip()]))
                        st.rerun()
                    else:
                        st.error("Add a question, answer and self-check.")
        left, right = st.columns(2)
        if left.button("Restore" if i in state.excluded else "Exclude from deck"):
            state.excluded.symmetric_difference_update({i})
            st.rerun()
        if right.button("Regenerate card", disabled=client is None):
            try:
                with st.spinner("Checking a replacement against the original pages…"):
                    content, _ = evidence(doc, card.pages, state.used_vision)
                    new = checked(client, model, content, card.pages, 1,
                                  MODES[state.used_mode] + " Test the same idea from a different angle: " + card.question)
                if new:
                    cards[i] = new[0]
                    st.rerun()
                else:
                    st.warning("No supported replacement found. Original retained.")
            except Exception as exc:
                st.error(f"Replacement failed ({type(exc).__name__}). Original retained.")
    selected = list(unique(c for j, c in enumerate(cards) if j not in state.excluded))
    st.subheader(f"Export {len(selected)} of {len(cards)} cards")
    st.caption("Excluded cards and duplicate questions are omitted.")
    images = st.checkbox("Include source slides on the back", True)
    signature = (state.digest, images, tuple(c.model_dump_json() for c in selected))
    if st.button("Build Anki deck", type="primary", disabled=not selected):
        with st.spinner("Packaging cards…"):
            state.download = (signature, package(doc, state.digest, title, selected, images))
    if state.get("download") and state.download[0] == signature:
        st.download_button("Download .apkg", state.download[1], file_name=title + ".apkg",
                           mime="application/octet-stream")


def workspace(doc, title):
    key = setting("OPENAI_API_KEY")
    model = setting("OPENAI_MODEL", "gpt-6-luna")
    if model in {"gpt-4o-mini", "gpt-4o-mini-2024-07-18"}:
        model = "gpt-6-luna"
    client = OpenAI(api_key=key, timeout=90, max_retries=2) if key else None
    if not client:
        st.info("Preview is available. Set OPENAI_API_KEY in Streamlit secrets or the environment to generate cards.")
    pages = list(range(1, len(doc)+1))
    if "selected" not in state:
        state.selected = set(pages)
    with st.expander("Select lecture pages", expanded=not state.get("cards")):
        section = st.selectbox("Page range", range(0, len(doc), 8),
                               format_func=lambda x: f"{x+1}–{min(x+8,len(pages))} of {len(pages)}",
                               key="range_" + state.digest)
        visible = pages[section:section+8]
        for col, label, group, value in zip(st.columns(4),
                ["Select all", "Clear all", "Select range", "Clear range"],
                [pages, pages, visible, visible], [True, False, True, False]):
            col.button(label, on_click=select, args=(group, value))
        for j, n in enumerate(visible):
            if j % 2 == 0:
                cols = st.columns(2)
            with cols[j % 2]:
                st.image(render(doc, n, 460))
                if st.checkbox(f"Page {n}", value=n in state.selected, key=f"page_{state.digest}_{n}"):
                    state.selected.add(n)
                else:
                    state.selected.discard(n)
    st.caption(f"{len(state.selected)} of {len(doc)} pages selected")
    mode = st.radio("Learning mode", list(MODES), horizontal=True)
    st.caption(MODES[mode])
    density = st.slider("Card budget per page, averaged within each group", 1, 5, 2)
    vision = st.checkbox("Analyze diagrams and scanned pages", True)
    st.caption("Generation sends selected text" + (" and page images" if vision else "") +
               " to OpenAI. API charges apply. New results replace the current review.")
    if st.button("Generate cards", disabled=not client or not state.selected, type="primary"):
        bar = st.progress(0, text="Finding lecture objectives…")
        try:
            result, warnings = generate(client, model, doc, sorted(state.selected), mode,
                                        density, vision, bar.progress)
            state.warnings = warnings
            if result:
                state.update(cards=result, excluded=set(), used_mode=mode, used_vision=vision,
                             version=state.get("version", 0)+1, download=None,
                             source_pages=sorted(state.selected))
            else:
                st.warning("No new cards passed review. Any previous deck is unchanged.")
        except Exception as exc:
            st.error(f"Generation failed ({type(exc).__name__}). Check model, API key and quota.")
        finally:
            bar.empty()
    for message in state.get("warnings", []):
        st.warning(message)
    if state.get("cards"):
        covered = {p for c in state.cards for p in c.pages}
        unused = sorted(set(state.source_pages) - covered)
        st.caption(f"Last deck · {state.used_mode} · {len(covered)} pages cited" +
                   (f" · Uncited pages {unused}" if unused else ""))
        review(doc, title, client, model)


from studio import header, steps

header()
with st.container(key="studio"):
    progress_slot = st.empty()
    upload = st.file_uploader("Choose a lecture PDF", type="pdf", key="lecture", label_visibility="collapsed")
with st.container(key="note"):
    st.html("Only upload materials you have permission to share with OpenAI.<br>Some in-house lectures may be copyrighted or restricted by your school.")
raw = upload.getvalue() if upload else b""
digest = hashlib.sha256(raw).hexdigest()
if state.get("digest") != digest:
    for name in ("selected", "cards", "warnings", "download", "source_pages", "excluded"):
        state.pop(name, None)
    state.digest = digest
if upload:
    try:
        pdf = pymupdf.open(stream=raw, filetype="pdf")
    except Exception:
        st.error("Could not read this PDF. Try exporting a fresh copy.")
        st.stop()
    with pdf:
        if pdf.needs_pass or not len(pdf):
            st.error("Choose an unlocked PDF with at least one page.")
        else:
            workspace(pdf, Path(upload.name).stem)


with progress_slot:
    steps()
