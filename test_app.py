import io
import json
import sqlite3
import unittest
import zipfile
from unittest.mock import patch

import pymupdf
from streamlit.testing.v1 import AppTest
from engine import Card, generate

CARD = Card(question="Why does ice melt?", answer="It absorbs heat.",
            explanation="Heating disrupts the crystal lattice.", checklist=["Energy input"],
            concept="Phase change", kind="Mechanism", pages=[1])


class Workflow(unittest.TestCase):
    def test_flow(self):
        with pymupdf.open() as doc:
            doc.new_page().insert_text((50, 50), "Ice absorbs heat to melt.")
            doc.new_page()
            raw = doc.tobytes()
        app = AppTest.from_file("app.py")
        app.secrets["OPENAI_API_KEY"] = "test"
        app.run()
        app.file_uploader[0].upload("Lecture.pdf", raw, "application/pdf").run()

        def button(label):
            return next(b for b in app.button if b.label == label)

        self.assertFalse(app.exception)
        button("Clear all").click().run()
        self.assertTrue(button("Generate cards").disabled)
        button("Select all").click().run()
        with patch("engine.request", side_effect=["Phase change", [CARD], [CARD, CARD, CARD.model_copy(update={"pages":[55]})]]) as request:
            app.secrets["OPENAI_MODEL"] = "gpt-4o-mini"
            button("Generate cards").click().run()
            self.assertEqual(request.call_args.args[1], "gpt-6-luna")
        self.assertFalse(app.exception)
        self.assertEqual(len(app.session_state["cards"]), 1)
        app.text_area[1].set_value("Heat <input>")
        button("Save changes").click().run()
        button("Exclude from deck").click().run()
        self.assertTrue(button("Build Anki deck").disabled)
        button("Restore").click().run()
        button("Build Anki deck").click().run()
        self.assertFalse(app.exception)
        with zipfile.ZipFile(io.BytesIO(app.session_state["download"][1])) as z:
            self.assertEqual(len(json.loads(z.read("media"))), 1)
            self.assertTrue(z.read("0").startswith(b"\xff\xd8"))
            db = sqlite3.connect(":memory:")
            db.deserialize(z.read("collection.anki2"))
            self.assertIn("Heat &lt;input&gt;", db.execute("select flds from notes").fetchone()[0])
            db.close()

    def test_blank_text(self):
        with pymupdf.open() as doc:
            doc.new_page()
            cards, warnings = generate(None, "", doc, [1], "Conceptual", 1, False, lambda *args: None)
            self.assertFalse(cards)
            self.assertTrue(warnings)
