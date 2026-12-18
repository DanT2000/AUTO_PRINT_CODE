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

# ================================================================ Task 2: «Новый урок» — материалы, задание, урок

ANSWER = """~~~markdown
---
title: Функции
---

## Знакомство · 20 мин

![Слайд 1](slide:1)

> [!say]
> Добрый день!

## Итоги · 25 мин

![Слайд 3](slide:3)

> [!task]
> Напишите функцию.
~~~"""


def wait(pred, timeout: float = 8) -> bool:
    import time
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if pred():
            return True
        pump(30)
    return pred()


class WizardFilesBase(NoPowerPoint):
    """Команды «Нового урока» без страницы: своя программа (без окна на экране), сообщения — в self.said."""
    app = None
    port = 18994

    @classmethod
    def setUpClass(cls):
        from apphelp import make_app
        from autoprint.storage import Template
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from apphelp import stage
        plan = Template("Пара", [stage("Начало", 10, id="p1"), stage("Работа", 35, id="p2")], id="PL", kind="plan")
        cls.app = make_app([plan], cls.port)

    @classmethod
    def tearDownClass(cls):
        a = cls.app
        a._quitting = True
        a.shutdown()
        a.window.hide()
        pump()

    def setUp(self):
        super().setUp()
        from autoprint import ai
        self.app.settings.ai_provider = ""
        self.said: list[str] = []
        old = self.app._notify
        self.app._notify = lambda text, *a, **kw: self.said.append(str(text))
        self.addCleanup(setattr, self.app, "_notify", old)
        self.assertFalse(ai.configured(self.app.settings))

    def call(self, **d):
        return self.app.commands.call(d)

    def clip(self) -> str:
        from PySide6.QtGui import QGuiApplication
        return QGuiApplication.clipboard().text()

    def new_lessons(self, before):
        return [t for t in self.app.store.templates if t.id not in before]

    def finish_job(self, r):
        self.assertTrue(r["ok"], r)
        jid = r["result"]["job"]
        self.assertTrue(wait(lambda: self.app.jobs.get(jid) is not None and self.app.jobs.get(jid).done, 15))
        self.assertEqual(self.app.jobs.get(jid).error, "")


class WizardFilesTest(WizardFilesBase):
    """Задание для своего чата, предпросмотр ответа, создание урока."""

    def test_copy_prompt_text_mode_carries_slides(self):
        """Свой чат без файлов (DeepSeek): текст слайдов и заметки — в задании, прикладывать ничего не нужно."""
        deck = three_slides("ds", hidden=True)
        r = self.call(cmd="copy_prompt", plan="none", topic="Функции", files=[deck], mode="text")
        self.assertTrue(r["ok"], r)
        p = self.clip()
        self.assertEqual(r["result"]["chars"], len(p))
        self.assertIn("=== Слайд 1 ===", p)
        self.assertIn("Функции в Python", p)                         # текст слайда
        self.assertIn("Добрый день, сегодня функции", p)             # заметки докладчика
        self.assertIn("1. Титул", p)                                   # список слайдов: каждый — на место
        self.assertIn("3. Итоги", p)
        self.assertNotIn("2. Функции", p)                              # скрытый слайд — не в списке
        self.assertNotIn("приложен к сообщению", p)
        msg = next(s for s in self.said if "прикладывать" in s)
        self.assertIn("свой чат, ответ", msg)                            # запятая в тексте — на месте
        from autoprint.wizard import _plural
        n = len(p)
        self.assertIn(f"{n:,}".replace(",", "\u00a0") + " " + _plural(n, "знак", "знака", "знаков"), msg)

    def test_copy_prompt_files_mode_names_files(self):
        """Свой чат с файлами: в задании список слайдов, сами файлы прикладывают; имена — в подсказке."""
        deck = three_slides("chat")
        r = self.call(cmd="copy_prompt", plan="PL", files=[deck], mode="files")
        self.assertTrue(r["ok"], r)
        p = self.clip()
        self.assertNotIn("=== Слайд", p)
        self.assertIn("приложен к сообщению", p)
        self.assertIn("1. Титул", p)
        self.assertIn("Заметки: Скажи: Добрый день", p)
        self.assertIn("chat.pptx", " ".join(self.said))

    def test_copy_prompt_book_pdf_is_material_not_slides(self):
        book = make_pdf(TMP / "metod.pdf", ["Глава 1. Функции", "Глава 2. Аргументы"])
        self.call(cmd="copy_prompt", plan="none", files=[book], mode="text")
        p = self.clip()
        self.assertIn("Глава 2. Аргументы", p)
        self.assertNotIn("СЛАЙДЫ:", p)

    def test_paste_preview_with_deck_no_powerpoint_on_preview(self):
        from autoprint import slides
        calls = []
        slides.export_pdf = lambda p: calls.append(p)
        r = self.call(cmd="paste_preview", plan="none", text=ANSWER, files=[three_slides("pv")])
        self.assertTrue(r["ok"], r)
        res = r["result"]
        self.assertTrue(res["ok"], res)
        self.assertIn("из презентации «pv»", res["summary"])
        self.assertFalse(res["slides_empty"])
        self.assertEqual(calls, [])                                    # PowerPoint — только при создании, в фоне

    def test_create_from_chat_answer_fills_slides_in_background(self):
        import threading
        from autoprint import slides
        deck = three_slides("bg", hidden=True)
        pdf = make_pdf(TMP / "bg-export.pdf", ["Титул", "Итоги"], landscape=True)   # скрытый слайд PowerPoint не сохранил
        threads = []
        slides.export_pdf = lambda p: (threads.append(threading.current_thread()), pdf)[1]
        before = {t.id for t in self.app.store.templates}
        self.finish_job(self.call(cmd="wizard_create", source="paste", plan="none", topic="Функции", text=ANSWER,
                                  files=[deck]))
        self.assertTrue(threads and threads[0] is not threading.main_thread())
        (t,) = self.new_lessons(before)
        imgs = {b.slide: b.text for b in t.blocks if b.type == BLOCK_IMAGE}
        self.assertEqual(sorted(imgs), [1, 3])
        self.assertTrue(imgs[1] and imgs[3] and imgs[1] != imgs[3])
        self.assertEqual(t.title, "Функции")
        self.app.delete_lesson(t)

    def test_create_from_chat_bad_answer_errors_at_once(self):
        with self.assertRaises(ValueError):                           # страница покажет причину сразу, без работы в фоне
            self.call(cmd="wizard_create", source="paste", plan="none", text="   ", files=[three_slides("bad")])
        self.assertEqual([j for j in self.app.jobs.items if not j.done], [])

    def test_create_without_ai_from_deck(self):
        """«Без нейросети» с презентацией: урок из неё как есть; с планом — этапы плана, слайды в первом этапе."""
        deck = three_slides("asis")
        make_pdf(TMP / "asis.pdf", ["Титул", "Функции", "Итоги"], landscape=True)
        self.app.settings.lesson_minutes = 60
        before = {t.id for t in self.app.store.templates}
        self.finish_job(self.call(cmd="wizard_create", source="manual", plan="none", files=[deck]))
        (t,) = self.new_lessons(before)
        self.assertEqual(t.title, "asis")
        self.assertEqual([(b.title, b.minutes) for b in t.blocks if b.type == BLOCK_STAGE][:1], [("Презентация", 50)])
        self.assertEqual([b.slide for b in t.blocks if b.type == BLOCK_IMAGE], [1, 2, 3])
        self.app.delete_lesson(t)
        before = {t.id for t in self.app.store.templates}
        self.finish_job(self.call(cmd="wizard_create", source="manual", plan="PL", topic="Функции", files=[deck]))
        (t,) = self.new_lessons(before)
        self.assertEqual((t.title, t.plan_id), ("Функции", "PL"))
        self.assertEqual([b.title for b in t.blocks if b.type == BLOCK_STAGE][:2], ["Начало", "Работа"])
        self.app.delete_lesson(t)

    def test_create_without_ai_no_files_as_before(self):
        before = {t.id for t in self.app.store.templates}
        r = self.call(cmd="wizard_create", source="manual", plan="PL", topic="Пусто")
        self.assertTrue(r["ok"] and r["result"].get("lesson"), r)
        (t,) = self.new_lessons(before)
        self.app.delete_lesson(t)

    def test_ai_with_deck_lists_slides_and_fills_them(self):
        from autoprint import ai, slides
        s = self.app.settings
        s.ai_provider = "custom"
        s.ai_urls["custom"] = "http://127.0.0.1:9"
        s.ai_models["custom"] = "m"
        seen = []

        def fake(settings, system, user, cancel=None, on_status=None, on_progress=None, files=(), **kw):
            seen.append((system, user))
            return ANSWER, "Своё"
        old = ai.ask
        ai.ask = fake
        self.addCleanup(setattr, ai, "ask", old)
        deck = three_slides("aideck")
        pdf = make_pdf(TMP / "aideck-export.pdf", ["Титул", "Функции", "Итоги"], landscape=True)
        slides.export_pdf = lambda p: pdf
        before = {t.id for t in self.app.store.templates}
        self.finish_job(self.call(cmd="wizard_create", source="ai", plan="none", topic="Функции", files=[deck]))
        system, user = seen[0]
        self.assertIn("СЛАЙДЫ:", system)
        self.assertIn("3. Итоги", system)
        self.assertIn("=== Слайд 2 ===", user)                       # текст презентации — нейросети
        (t,) = self.new_lessons(before)
        self.assertTrue(all(b.text for b in t.blocks if b.type == BLOCK_IMAGE))
        self.app.delete_lesson(t)


# ================================================================ Task 3: «+ → Презентация…» в уроке

class PresentationInsertTest(AppPage):
    route = "#/lesson/L1"
    port = 18995

    def setUp(self):
        from autoprint import slides
        old = slides.export_pdf
        self.pdf = make_pdf(TMP / "ins-export.pdf", ["Титул", "Функции", "Итоги"], landscape=True)
        slides.export_pdf = lambda p: self.pdf
        self.addCleanup(setattr, slides, "export_pdf", old)
        self.assertTrue(self.wait_js("document.querySelectorAll('.insbtn').length > 1", 10))

    def tearDown(self):
        self.js("document.body.click(); true")
        pump(100)
        super().tearDown()

    def open_menu(self, after: str):
        self.js(f"document.body.click(); document.querySelector('.ins[data-after=\"{after}\"] .insbtn').click(); true")
        self.assertTrue(self.wait_js("!!document.querySelector('body > .menu.insert')"))

    def labels(self):
        return self.js("[...document.querySelectorAll('body > .menu .mi .ml')].map(x => x.textContent)")

    def test_menu_item_under_picture(self):
        self.open_menu("n1")
        ls = self.labels()
        self.assertIn("Презентация…", ls)
        self.assertEqual(ls.index("Презентация…"), ls.index("Картинка или слайд…") + 1)

    def test_insert_whole_presentation_after_place(self):
        deck = three_slides("ins")
        picked = []
        old = self.app.commands.call_pick_files
        self.app.commands.call_pick_files = lambda d: (picked.append(d.get("purpose")), [deck])[1]
        self.addCleanup(setattr, self.app.commands, "call_pick_files", old)
        t = self.store.get("L1")
        stages = [b.id for b in t.blocks if b.type == BLOCK_STAGE]
        self.open_menu("n1")
        self.js("[...document.querySelectorAll('body > .menu .mi')].find(b => b.textContent.includes('Презентация…')).click(); true")
        self.assertTrue(self.wait_py(lambda: sum(1 for b in t.blocks if b.type == BLOCK_IMAGE) == 3, 15))
        self.assertEqual(picked, ["deck"])
        ids = [b.id for b in t.blocks]
        types = [b.type for b in t.blocks]
        at = ids.index("n1")
        self.assertEqual(types[at + 1], BLOCK_IMAGE)                    # сразу после места «+»
        self.assertEqual([b.slide for b in t.blocks if b.type == BLOCK_IMAGE], [1, 2, 3])
        self.assertTrue(all(b.text for b in t.blocks if b.type == BLOCK_IMAGE))
        self.assertEqual([b.id for b in t.blocks if b.type == BLOCK_STAGE], stages)   # этапы урока — как были
        self.assertEqual(ids.index("c1"), at + 1 + 6)                    # 3 слайда + 3 заметки, код — после них
        self.assertTrue(self.wait_js("document.querySelectorAll('#main .blk[data-id] img').length >= 3", 10))
        for b in [b for b in t.blocks if b.type in (BLOCK_IMAGE, BLOCK_MARKDOWN) and b.id != "n1"]:
            t.blocks.remove(b)
        self.app.lesson._after_edit(t, [])

    def test_refused_during_broadcast(self):
        old = self.app.efir.live_webinar                                 # сам эфир не запускаем: подменяем «идёт ли»
        self.app.efir.live_webinar = lambda: object()
        try:
            with self.assertRaises(ValueError):
                self.app.commands.call({"cmd": "place_presentation", "lesson": "L1", "after": "n1",
                                        "path": three_slides("live")})
        finally:
            self.app.efir.live_webinar = old
        self.assertEqual([j for j in self.app.jobs.items if not j.done], [])


# ================================================================ Task 4: шаг 2 «Нового урока» в окне

class WizardPageBase(AppPage):
    """Шаг 2 «Нового урока» в окне (Edge без окна на экране): переходы, выбор файлов, поля."""
    route = "#/lessons"
    port = 18996

    def setUp(self):
        from autoprint import app_state, slides
        self.app.settings.ai_provider = ""
        app_state._CLI = {"claude": False, "codex": False}
        self.addCleanup(setattr, app_state, "_CLI", None)
        old = slides.export_pdf
        self.export = make_pdf(TMP / "page-export.pdf", ["Титул", "Функции", "Итоги"], landscape=True)
        slides.export_pdf = lambda p: self.export
        self.addCleanup(setattr, slides, "export_pdf", old)
        self.deck = three_slides("page")
        self.app.publish_now()

    def tearDown(self):
        for j in list(self.app.jobs.items):
            self.app.jobs.dismiss(j.id)
        self.js("location.hash = '#/lessons'; true")
        pump(100)
        super().tearDown()

    def step2(self, plan="none"):
        self.go(f"#/new/text?plan={plan}", "wizard")
        self.assertTrue(self.wait_js("!!document.querySelector('#topic')"))

    def source(self, src):
        self.click(f".wsrc[data-src={src}]")
        self.assertTrue(self.wait_js(f"document.querySelector('.wsrc[data-src={src}]').getAttribute('aria-pressed') === 'true'"))

    def attach(self):
        old = self.app.commands.call_pick_files
        self.app.commands.call_pick_files = lambda d: [self.deck]
        self.addCleanup(setattr, self.app.commands, "call_pick_files", old)
        self.click("#pickMaterial")
        self.assertTrue(self.wait_js("document.querySelector('#matFiles').textContent.includes('page.pptx')"))
        self.assertTrue(self.js("!!document.querySelector('#matFiles .mfile.deck')"))

    def set_value(self, sel, value):
        self.js(f"{{ const e = document.querySelector({sel!r}); e.value = {value!r}; e.dispatchEvent(new Event('input', {{bubbles: true}})); }}")

    def clip(self) -> str:
        from PySide6.QtGui import QGuiApplication
        return QGuiApplication.clipboard().text()


class WizardPageTest(WizardPageBase):
    def test_chat_without_files_copies_text_and_counts(self):
        self.step2()
        self.attach()
        self.source("chattext")
        self.assertIn("прикладывать ничего не нужно", self.js("document.querySelector('#srcPanel').textContent"))
        self.click("#copyTask")
        self.assertTrue(self.wait_js("/Скопировано: [\\d\\s\\u00a0]+ знак/.test(document.querySelector('#copiedInfo').textContent)"))
        self.assertIn("=== Слайд 1 ===", self.clip())

    def test_chat_with_files_names_them(self):
        self.step2()
        self.attach()
        self.source("chat")
        self.assertIn("приложите файлы: page.pptx", self.js("document.querySelector('#srcPanel').textContent"))
        self.click("#copyTask")
        self.assertTrue(self.wait_js("document.querySelector('#copiedInfo').textContent.startsWith('Скопировано')"))
        self.assertNotIn("=== Слайд", self.clip())
        self.assertIn("1. Титул", self.clip())

    def test_chat_answer_slides_from_deck(self):
        self.step2()
        self.attach()
        self.source("chat")
        self.set_value("#pasteText", ANSWER)
        self.assertTrue(self.wait_js("document.querySelector('#pasteSummary').textContent.includes('из презентации «page»')", 6))
        self.assertTrue(self.js("document.querySelector('#pasteSlides').hidden"))
        before = {t.id for t in self.store.templates}
        self.click("#createLesson")
        self.assertTrue(self.wait_py(lambda: len([t for t in self.store.templates if t.id not in before]) == 1, 15))
        t = next(t for t in self.store.templates if t.id not in before)
        self.assertEqual([(b.slide, bool(b.text)) for b in t.blocks if b.type == BLOCK_IMAGE], [(1, True), (3, True)])
        self.app.delete_lesson(t)

    def test_without_ai_deck_as_is(self):
        self.step2()
        self.attach()
        self.source("manual")
        self.assertIn("Урок из «page.pptx»", self.js("document.querySelector('#srcPanel').textContent"))
        self.assertTrue(self.js("document.querySelector('.wmat-ai').hidden"))     # поле текста и «Что это» — не нужны
        before = {t.id for t in self.store.templates}
        self.click("#createLesson")
        self.assertTrue(self.wait_py(lambda: len([t for t in self.store.templates if t.id not in before]) == 1, 15))
        t = next(t for t in self.store.templates if t.id not in before)
        self.assertEqual([b.slide for b in t.blocks if b.type == BLOCK_IMAGE], [1, 2, 3])
        self.app.delete_lesson(t)

    def test_old_paste_address_opens_chat(self):
        self.go("#/new/text?plan=none&src=paste", "wizard")
        self.assertTrue(self.wait_js("document.querySelector('.wsrc[aria-pressed=true]') && "
                                     "document.querySelector('.wsrc[aria-pressed=true]').dataset.src === 'chat'"))

    def test_step1_dropped_deck_goes_to_step2_attached(self):
        before = {t.id for t in self.store.templates}
        self.go("#/new", "wizard")
        self.assertTrue(self.wait_js("!!document.querySelector('#planCards')"))
        self.app.drop([self.deck])
        self.assertTrue(self.wait_js("location.hash.startsWith('#/new/text') && "
                                     "!!document.querySelector('#matFiles') && document.querySelector('#matFiles').textContent.includes('page.pptx')"))
        pump(300)
        self.assertEqual([t.id for t in self.store.templates if t.id not in before], [])   # не импортирован как есть
        self.js("document.querySelector('#matFiles .mfile button').click(); true")       # убрать — на месте пусто
        self.assertTrue(self.wait_js("document.querySelector('#matFiles').textContent === ''"))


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


# ================================================================ после проверки: методичка рядом, битые файлы

def broken(name: str) -> str:
    p = TMP / name
    p.write_bytes(b"not a presentation at all")
    return str(p)


class DeckChoiceTest(NoPowerPoint):
    """Какой файл — презентация, если прикреплено несколько: .pptx, потом альбомный PDF, потом любой PDF."""

    def test_slide_source_prefers_presentation(self):
        from autoprint.wizard import slide_source
        book = make_pdf(TMP / "src-book.pdf", ["Глава 1"])
        wide = make_pdf(TMP / "src-wide.pdf", ["Титул"], landscape=True)
        deck = three_slides("src")
        self.assertEqual(slide_source([book, deck]), deck)          # методичка первой — презентация всё равно pptx
        self.assertEqual(slide_source([book, wide]), wide)          # PDF-слайды — альбомные, методичка — нет
        self.assertEqual(slide_source([wide, deck]), deck)          # PDF самой презентации рядом — заметки из pptx
        self.assertEqual(slide_source([book]), book)                # одна методичка — её страницы, как раньше
        self.assertEqual(slide_source([deck, wide], wide), wide)    # выбранная кнопкой — главнее
        self.assertEqual(slide_source([]), "")

    def test_prompt_slides_broken_file_is_empty(self):
        from autoprint import slides
        self.assertEqual(slides.prompt_slides(broken("broken-a.pptx")), [])


class DeckChoiceAppTest(WizardFilesBase):
    """Те же правила в командах «Нового урока»."""
    port = 18990

    def test_deck_of(self):
        book = make_pdf(TMP / "do-book.pdf", ["Глава"])
        deck = three_slides("do")
        self.assertEqual(self.call(cmd="deck_of", files=[book, deck])["result"], deck)
        self.assertEqual(self.call(cmd="deck_of", files=[book, deck], slides=book)["result"], book)
        self.assertEqual(self.call(cmd="deck_of", files=[])["result"], "")

    def test_without_ai_book_first_takes_pptx_with_notes(self):
        book = make_pdf(TMP / "na-book.pdf", ["Глава 1", "Глава 2", "Глава 3", "Глава 4"])
        deck = three_slides("na")
        before = {t.id for t in self.app.store.templates}
        self.finish_job(self.call(cmd="wizard_create", source="manual", plan="none", topic="Ф", files=[book, deck]))
        (t,) = self.new_lessons(before)
        self.assertEqual([b.slide for b in t.blocks if b.type == BLOCK_IMAGE], [1, 2, 3])
        self.assertIn("Добрый день", " ".join(b.text for b in t.blocks if b.type == BLOCK_MARKDOWN))
        self.app.delete_lesson(t)

    def test_copy_prompt_book_first_still_lists_slides(self):
        book = make_pdf(TMP / "cp-book.pdf", ["Глава 1"])
        r = self.call(cmd="copy_prompt", plan="none", files=[book, three_slides("cp")], mode="files")
        self.assertTrue(r["ok"], r)
        self.assertIn("3. Итоги", self.clip())

    def test_copy_prompt_broken_pptx_still_copies(self):
        r = self.call(cmd="copy_prompt", plan="none", topic="Циклы", files=[broken("broken-b.pptx")], mode="text")
        self.assertTrue(r["ok"], r)
        self.assertIn("Циклы", self.clip())


class DeckChoicePageTest(WizardPageBase):
    """Шаг 2: отмечена та презентация, из которой возьмутся слайды; файл из «Подставить слайды…» — главный."""
    port = 18989

    def attach_files(self, paths):
        for _ in range(10):                                  # мастер помнит файлы прошлого теста — убрать
            n = self.js("document.querySelectorAll('#matFiles .mfile').length")
            if not n:
                break
            self.js("document.querySelector('#matFiles .mfile button').click(); true")
            self.assertTrue(self.wait_js(f"document.querySelectorAll('#matFiles .mfile').length < {n}"))
        old = self.app.commands.call_pick_files
        self.app.commands.call_pick_files = lambda d: list(paths) if d.get("purpose") == "material" else old(d)
        self.addCleanup(setattr, self.app.commands, "call_pick_files", old)
        self.click("#pickMaterial")
        self.assertTrue(self.wait_js(f"document.querySelectorAll('#matFiles .mfile').length === {len(paths)}"))

    def deck_chip(self):
        return self.js("(document.querySelector('#matFiles .mfile.deck') || {}).textContent || ''")

    def test_book_first_marks_pptx(self):
        book = make_pdf(TMP / "pg-book.pdf", ["Глава 1", "Глава 2"])
        self.step2()
        self.attach_files([book, self.deck])
        self.assertTrue(self.wait_js("(document.querySelector('#matFiles .mfile.deck') || {}).textContent === 'page.pptx'"),
                        self.deck_chip())
        self.source("manual")
        self.assertIn("Урок из «page.pptx»", self.js("document.querySelector('#srcPanel').textContent"))

    def test_picked_presentation_wins(self):
        other = make_pdf(TMP / "pg-other.pdf", ["1", "2", "3", "4", "5"], landscape=True)
        answer = ANSWER.replace("slide:3", "slide:5").replace("Слайд 3", "Слайд 5")
        self.assertIn("slide:5", answer)
        self.step2()
        self.attach_files([self.deck])
        self.source("chat")
        self.set_value("#pasteText", answer)
        self.assertTrue(self.wait_js("!document.querySelector('#pasteSlides').hidden", 6))   # слайда 5 в page.pptx нет
        old = self.app.commands.call_pick_files
        self.app.commands.call_pick_files = lambda d: [other] if d.get("purpose") == "presentation" else old(d)
        self.click("#pasteSlides")
        self.assertTrue(self.wait_js("document.querySelector('#pasteSummary').textContent.includes('из презентации «pg-other»')", 6),
                        self.js("document.querySelector('#pasteSummary').textContent"))
        self.assertEqual(self.deck_chip(), "pg-other.pdf")
        self.assertTrue(self.js("document.querySelector('#pasteSlides').hidden"))


class BrokenPresentationInsertTest(AppPage):
    """«+ → Презентация…» с битым файлом: в уроке видно, почему слайдов нет, — по-русски."""
    route = "#/lesson/L1"
    port = 18997

    def setUp(self):
        from autoprint import slides
        self.exported = []
        old = slides.export_pdf
        slides.export_pdf = lambda p: self.exported.append(p)          # PowerPoint по-настоящему не запускаем
        self.addCleanup(setattr, slides, "export_pdf", old)

    def test_broken_file_says_why(self):
        said = []
        old = self.app._notify
        self.app._notify = lambda text, *a, **kw: said.append((str(text), kw.get("warn")))
        self.addCleanup(setattr, self.app, "_notify", old)
        r = self.app.commands.call({"cmd": "place_presentation", "lesson": "L1", "after": "n1",
                                    "path": broken("Урок 5.pptx")})
        jid = r["result"]["job"]
        self.assertTrue(self.wait_py(lambda: self.app.jobs.get(jid).done, 15))
        self.assertTrue(self.wait_py(lambda: bool(said), 5), "ошибка не показана")
        text, warn = said[-1]
        self.assertTrue(warn)
        self.assertIn("Урок 5.pptx", text)
        self.assertNotIn("zip", text.lower())
        self.assertEqual(self.exported, [])                              # битый файл — PowerPoint даже не зовём
        self.app.jobs.dismiss(jid)


if __name__ == "__main__":
    unittest.main(verbosity=2)
