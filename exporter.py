import re
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

import genanki

from engine import render, unique


def html(value):
    return escape(value).replace("\n", "<br>")


def package(doc, digest, title, cards, images):
    model = genanki.Model(
        1670431792, "Master Anki Generator v1",
        fields=[{"name": n} for n in "Question Answer Explanation Checklist Source Slides Concept Kind".split()],
        templates=[dict(name="Explain", qfmt="{{Question}}", afmt="""
        {{FrontSide}}<hr id="answer"><strong>{{Answer}}</strong>
        <p>{{Explanation}}</p><small>SELF-CHECK</small><ul>{{Checklist}}</ul>
        <small>{{Concept}} · {{Kind}} · {{Source}}</small>
        {{#Slides}}<details><summary>Lecture slides</summary>{{Slides}}</details>{{/Slides}}""")],
        css=""".card{font:20px/1.5 -apple-system,sans-serif;text-align:left;max-width:680px;margin:auto;padding:18px}
        strong,summary{color:#087968}.nightMode strong,.nightMode summary{color:#69daca}
        small{opacity:.75}details{margin-top:1em}img{max-width:100%;display:block;margin:12px auto}""")
    deck = genanki.Deck(2**30 + int(digest[:7], 16), title)
    with TemporaryDirectory() as tmp:
        media = {}
        for c in unique(cards):
            slides = ""
            for page in sorted(set(c.pages)) if images else []:
                if page not in media:
                    path = Path(tmp) / f"mag_{digest[:20]}_{page}.jpg"
                    path.write_bytes(render(doc, page, 1440))
                    media[page] = path
                slides += f'<img src="{media[page].name}">'
            source = title + " · pp. " + ", ".join(map(str, c.pages))
            fields = [html(c.question), html(c.answer), html(c.explanation),
                      "".join(f"<li>{html(x)}</li>" for x in c.checklist),
                      html(source), slides, html(c.concept), html(c.kind)]
            tag = re.sub(r"[^\w-]+", "_", c.concept).strip("_") or "General"
            deck.add_note(genanki.Note(model=model, fields=fields,
                          tags=["MasterAnki::" + c.kind, "Concept::" + tag],
                          guid=genanki.guid_for(digest, c.question.strip().casefold())))
        output = Path(tmp) / "deck.apkg"
        pkg = genanki.Package(deck)
        pkg.media_files = [str(p) for p in media.values()]
        pkg.write_to_file(str(output))
        return output.read_bytes()
