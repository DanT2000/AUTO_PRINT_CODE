"""1.3.3 — по отзыву коллеги: меню «+» (вставить блок) читается — подсказка не налезает на название и не мельчит;
презентация целиком — в урок и в «Новый урок»; задание для чата без файлов (DeepSeek) несёт текст презентации.
Без окон на экране, PowerPoint по-настоящему не запускается.

    python tests/test_v133.py
"""
from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apphelp import AppPage, pump  # noqa: E402

from autoprint.storage import BLOCK_IMAGE, BLOCK_MARKDOWN, BLOCK_STAGE  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="autoprint-v133-"))


def make_pdf(path: Path, pages: list[str], landscape: bool = False) -> str:
    """PDF: по странице на строку; landscape — альбомные страницы, как у презентации."""
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QFont, QPageLayout, QPageSize, QPainter, QPdfWriter
    w = QPdfWriter(str(path))
    w.setPageSize(QPageSize(QPageSize.PageSizeId.A5))
    w.setPageOrientation(QPageLayout.Orientation.Landscape if landscape else QPageLayout.Orientation.Portrait)
    p = QPainter(w)
    p.setFont(QFont("Segoe UI", 28))
    for i, text in enumerate(pages):
        if i:
            w.newPage()
        p.drawText(QRect(200, 200, 4000, 3000), 0, text)
    p.end()
    return str(path)


P_NS = ('xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')


def _sp(text: str, ph: str = "") -> str:
    paras = "".join(f"<a:p><a:r><a:t>{t}</a:t></a:r></a:p>" for t in text.split("\n"))
    nv = f'<p:nvSpPr><p:cNvPr id="1" name="x"/><p:cNvSpPr/><p:nvPr>{f"<p:ph type={chr(34)}{ph}{chr(34)}/>" if ph else ""}</p:nvPr></p:nvSpPr>'
    return f"<p:sp>{nv}<p:txBody>{paras}</p:txBody></p:sp>"


def make_pptx(path: Path, slides: list[dict], sections: list[tuple[str, list[int]]] | None = None) -> str:
    """slides: [{"title", "body", "notes", "hidden"}] в порядке показа; sections: [(название, [индексы слайдов])]."""
    ids = [256 + i for i in range(len(slides))]
    rels = "".join(f'<Relationship Id="rId{i + 10}" Target="slides/slide{i + 1}.xml" '
                   f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"/>'
                   for i in range(len(slides)))
    sld = "".join(f'<p:sldId id="{ids[i]}" r:id="rId{i + 10}"/>' for i in range(len(slides)))
    sect = ""
    if sections:
        sect = ('<p:extLst><p:ext uri="{521415D9-36F7-43E2-AB2F-B90AF26B5E84}">'
                '<p14:sectionLst xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main">'
                + "".join(f'<p14:section name="{name}" id="{{S{k}}}"><p14:sldIdLst>'
                          + "".join(f'<p14:sldId id="{ids[i]}"/>' for i in idx) + "</p14:sldIdLst></p14:section>"
                          for k, (name, idx) in enumerate(sections))
                + "</p14:sectionLst></p:ext></p:extLst>")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("ppt/presentation.xml", f"<p:presentation {P_NS}><p:sldIdLst>{sld}</p:sldIdLst>{sect}</p:presentation>")
        z.writestr("ppt/_rels/presentation.xml.rels",
                   f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>')
        for i, s in enumerate(slides, start=1):
            show = ' show="0"' if s.get("hidden") else ""
            z.writestr(f"ppt/slides/slide{i}.xml", f"<p:sld {P_NS}{show}><p:cSld><p:spTree>"
                       + _sp(s["title"], "title") + _sp(s.get("body", "")) + "</p:spTree></p:cSld></p:sld>")
            if s.get("notes"):
                z.writestr(f"ppt/slides/_rels/slide{i}.xml.rels",
                           '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                           f'<Relationship Id="rId2" Target="../notesSlides/notesSlide{i}.xml" Type="x"/></Relationships>')
                z.writestr(f"ppt/notesSlides/notesSlide{i}.xml", f"<p:notes {P_NS}><p:cSld><p:spTree>"
                           + _sp("", "sldImg") + _sp(s["notes"], "body") + "</p:spTree></p:cSld></p:notes>")
    return str(path)


def three_slides(name: str = "deck", hidden: bool = False, sections=None) -> str:
    """Презентация: «Титул», «Функции» (скрытый, если hidden), «Итоги» — с заметками докладчика."""
    return make_pptx(TMP / f"{name}.pptx", [
        {"title": "Титул", "body": "Функции в Python", "notes": "Скажи: Добрый день, сегодня функции."},
        {"title": "Функции", "body": "def имя(аргумент):", "notes": "Этап: Теория · 10 мин\nСпроси: Что такое функция?\n→ блок кода",
         "hidden": hidden},
        {"title": "Итоги", "body": "Что запомнили", "notes": "Задание: напишите функцию."},
    ], sections=sections)


class NoPowerPoint(unittest.TestCase):
    """PowerPoint не запускается: export_pdf подменён — «PowerPoint нет», если тест не подставил своё."""

    def setUp(self):
        from autoprint import slides
        old = slides.export_pdf
        slides.export_pdf = lambda p: None
        self.addCleanup(setattr, slides, "export_pdf", old)


# ================================================================ Task 1: презентация как набор слайдов

class DeckTest(NoPowerPoint):
    def test_is_deck(self):
        from autoprint import slides
        self.assertTrue(slides.is_deck(three_slides()))
        self.assertTrue(slides.is_deck(make_pdf(TMP / "wide.pdf", ["Один", "Два"], landscape=True)))
        self.assertFalse(slides.is_deck(make_pdf(TMP / "book.pdf", ["Глава 1", "Глава 2"])))   # методичка
        md = TMP / "x.md"
        md.write_text("# x", encoding="utf-8")
        self.assertFalse(slides.is_deck(str(md)))
        self.assertFalse(slides.is_deck(str(TMP / "нет.pdf")))

    def test_deck_slides_pdf_titles(self):
        from autoprint import slides
        pdf = make_pdf(TMP / "titles.pdf", ["Циклы for", "Цикл while"], landscape=True)
        got = [(s["n"], s["title"], s["hidden"]) for s in slides.deck_slides(pdf)]
        self.assertEqual(got, [(1, "Циклы for", False), (2, "Цикл while", False)])

    def test_page_map_hidden_slide(self):
        from autoprint import slides
        info = slides.deck_slides(three_slides("hid", hidden=True))
        pmap, dropped, warns = slides.page_map(info, 2)                # PowerPoint не сохранил скрытый слайд в PDF
        self.assertEqual((pmap, dropped), ({1: 1, 3: 2}, [2]))
        self.assertTrue(any("2" in w and "скрыт" in w.lower() for w in warns), warns)
        self.assertEqual(slides.page_map(info, 3)[:2], ({1: 1, 2: 2, 3: 3}, []))   # скрытый в PDF есть
        self.assertEqual(slides.page_map(info, 0)[:2], ({}, [2]))                   # PDF нет
        pmap, dropped, warns = slides.page_map(slides.deck_slides(three_slides("mism")), 2)
        self.assertEqual((pmap, dropped), ({1: 1, 2: 2}, []))
        self.assertTrue(any("2" in w and "3" in w for w in warns), warns)

    def test_deck_blocks_without_stages(self):
        """В открытый урок: слайды и заметки докладчика, без этапов (ни разделов PowerPoint, ни «Этап:»)."""
        from autoprint import slides
        deck = three_slides("sect", sections=[("Начало", [0]), ("Работа", [1, 2])])
        pdf = make_pdf(TMP / "sect-pages.pdf", ["Титул", "Функции", "Итоги"], landscape=True)
        blocks, warns = slides.deck_blocks(deck, pdf=pdf)
        self.assertEqual(warns, [])
        self.assertNotIn(BLOCK_STAGE, [b.type for b in blocks])
        self.assertEqual([(b.slide, b.title, bool(b.text)) for b in blocks if b.type == BLOCK_IMAGE],
                         [(1, "Титул", True), (2, "Функции", True), (3, "Итоги", True)])
        self.assertEqual([b.role for b in blocks if b.type == BLOCK_MARKDOWN], ["say", "ask", "task"])
        self.assertEqual(blocks[0].type, BLOCK_IMAGE)                  # слайд, под ним — его заметки

    def test_deck_blocks_no_pdf_keeps_places(self):
        from autoprint import slides
        blocks, warns = slides.deck_blocks(three_slides("nopdf"))     # PowerPoint нет, PDF рядом нет
        self.assertEqual([(b.slide, b.text) for b in blocks if b.type == BLOCK_IMAGE], [(1, ""), (2, ""), (3, "")])
        self.assertTrue(warns and "PDF" in warns[0], warns)
        self.assertNotIn("оба файла", " ".join(warns))

    def test_deck_blocks_pdf(self):
        from autoprint import slides
        blocks, warns = slides.deck_blocks(make_pdf(TMP / "only.pdf", ["Один", "Два"], landscape=True))
        self.assertEqual([(b.type, b.slide) for b in blocks], [(BLOCK_IMAGE, 1), (BLOCK_IMAGE, 2)])
        self.assertTrue(all(b.text for b in blocks))

    def test_deck_pdf(self):
        from autoprint import slides
        pdf = make_pdf(TMP / "a.pdf", ["x"], landscape=True)
        self.assertEqual(slides.deck_pdf(pdf), pdf)
        deck = three_slides("near")
        self.assertIsNone(slides.deck_pdf(deck))                       # PowerPoint нет, рядом PDF нет
        near = make_pdf(TMP / "near.pdf", ["a", "b", "c"], landscape=True)
        self.assertEqual(slides.deck_pdf(deck), near)                  # PDF рядом с тем же именем

    def test_prompt_slides(self):
        from autoprint import slides
        deck = three_slides("ps", hidden=True)
        self.assertEqual(slides.prompt_slides(deck), [(1, "Титул", "Скажи: Добрый день, сегодня функции."),
                                                      (3, "Итоги", "Задание: напишите функцию.")])
        self.assertEqual(slides.prompt_slides(deck, notes=False), [(1, "Титул", ""), (3, "Итоги", "")])
        self.assertEqual(slides.prompt_slides(make_pdf(TMP / "book2.pdf", ["Глава"])), [])   # методичка — не слайды
        self.assertEqual(slides.prompt_slides(""), [])

    def test_instruction_numbers_with_gaps(self):
        from autoprint import lesson_ai as L
        opt = L.Options(style=L.STYLE_SCENARIO, minutes=45)
        p = L.lesson_instruction(opt, slides=[(1, "Титул", ""), (3, "Итоги", "")])
        self.assertIn("из списка ниже", p)
        self.assertNotIn("с 1 по", p)
        self.assertIn("с 1 по 2", L.lesson_instruction(opt, slides=[(1, "А", ""), (2, "Б", "")]))

MEASURE = r"""(() => {
  const m = document.querySelector('body > .menu');
  if (!m) return null;
  const out = [];
  for (const b of m.querySelectorAll('.mi')) {
    const l = b.querySelector('.ml'), h = b.querySelector('.mh');
    if (!l || !h) continue;
    const lr = l.getBoundingClientRect(), hr = h.getBoundingClientRect();
    const cross = !(hr.left >= lr.right - 0.5 || hr.top >= lr.bottom - 0.5 || hr.right <= lr.left + 0.5 || hr.bottom <= lr.top + 0.5);
    out.push({ label: l.textContent, hint: h.textContent, cross, labelCut: l.scrollWidth > lr.width + 1,
      hintCut: h.scrollWidth > hr.width + 1 || h.scrollHeight > hr.height + 1,
      hintPx: parseFloat(getComputedStyle(h).fontSize), inside: hr.right <= b.getBoundingClientRect().right + 0.5 });
  }
  return out;
})()"""


class InsertMenuTest(AppPage):
    route = "#/lesson/L1"
    port = 18993

    def open_menu(self):
        self.assertTrue(self.wait_js("document.querySelectorAll('.insbtn').length > 1", 10))
        self.js("document.body.click(); document.querySelectorAll('.insbtn')[1].click(); true")
        self.assertTrue(self.wait_js("!!document.querySelector('body > .menu.insert')"))
        return self.js(MEASURE)

    def tearDown(self):
        self.js("document.documentElement.style.zoom = ''; document.body.click(); true")
        pump(100)
        super().tearDown()

    def check(self, rows):
        self.assertTrue(rows)
        for r in rows:
            name = f"{r['label']} — {r['hint']}"
            self.assertFalse(r["cross"], "подсказка налезает на название: " + name)
            self.assertFalse(r["labelCut"], "название обрезано: " + name)
            self.assertFalse(r["hintCut"], "подсказка обрезана: " + name)
            self.assertTrue(r["inside"], "подсказка вылезает за меню: " + name)
            self.assertGreaterEqual(r["hintPx"], 13, "подсказка мелкая: " + name)

    def test_hints_readable_normal_text(self):
        rows = self.open_menu()
        self.check(rows)
        labels = [r["label"] for r in rows]
        self.assertIn("Домашнее задание", labels)
        self.assertIn("Расскажи", labels)

    def test_hints_readable_large_text(self):
        """«Размер текста» в программе крупнее — подсказки переносятся под название, а не налезают."""
        self.js("document.documentElement.style.zoom = '1.25'; true")
        pump(200)
        self.check(self.open_menu())


if __name__ == "__main__":
    unittest.main(verbosity=2)
