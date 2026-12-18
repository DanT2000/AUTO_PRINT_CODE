# Презентация целиком и «урок с нейросетью» — план (1.3.3)

> Исполнение: inline (superpowers:executing-plans), владелец поручил довести до конца без остановок.

**Goal:** презентацию можно добавить в урок целиком; шаг 2 «Нового урока» — один понятный путь «материал →
кто напишет», задание для чата без файлов несёт текст презентации.

**Spec:** docs/superpowers/specs/2026-12-18-prezentaciya-i-neiroset-design.md

**Tech:** Python 3.14 + PySide6 (QtPdf), страницы — ES-модули в autoprint/efir/page, тесты — unittest
(`.venv\Scripts\python.exe tests\test_v133.py`), страницы — в невидимом Edge (tests/apphelp.AppPage).

## Global Constraints
- Тесты невидимы: никаких окон, PowerPoint по-настоящему не запускать (slides.export_pdf подменять).
- Тексты интерфейса — по-русски, как в программе; версия 1.3.3.
- Долгое (PowerPoint → PDF, отрисовка страниц) — только в фоне (app.jobs), не в потоке окна.

## Review Focus
- PPTX со скрытыми слайдами: номер «Слайд N» → нужная страница PDF.
- PDF-методичка (книжные страницы) не превращается в «для каждого слайда».
- Презентация без PowerPoint и без PDF рядом: места «Слайд N» остаются, урок создаётся, есть замечание.
- Вставка презентации в урок по плану: этапы не добавляются.
- Старый адрес `#/new/text?src=paste` и «Импорт → Ответ нейросети…».

### Task 1: slides — презентация как набор слайдов
Files: autoprint/slides.py, autoprint/lesson_ai.py, tests/test_v133.py
- `is_deck(path) -> bool`: .pptx — да; .pdf — первая страница альбомная.
- `deck_slides(path) -> list[dict]`: pptx — pptx_info; pdf — {n, title: первая строка, text, notes: "", hidden: False}.
- `page_map(slides, pages: int) -> dict[int, int]`: номер слайда → страница PDF (раскладка from_pptx; from_pptx
  переходит на неё) + замечания.
- `deck_pdf(path, export=True) -> str | None`: pdf — он сам; pptx — PDF рядом, иначе export_pdf.
- `deck_blocks(path, pdf=None, export=True) -> (blocks, warns)`: слайды и заметки без этапов.
- `prompt_slides(path, notes=True) -> list[tuple]`: (n, title, notes) видимых слайдов; не презентация — [].
- lesson_instruction: «для КАЖДОГО слайда из списка ниже» вместо «с 1 по N».
Tests: скрытый слайд → карта страниц; landscape/portrait PDF; deck_blocks без этапов; формулировка.

### Task 2: wizard — материалы, задание, создание урока
Files: autoprint/wizard.py, autoprint/app_cmd.py, tests/test_v133.py
- `wizard.slide_source(files, explicit="") -> str`; `deck_slide_maker(path)`; `slide_stub(path)` (без отрисовки).
- `call_copy_prompt`: files, mode "files" | "text"; текст файлов — в задание (text); список слайдов; → {chars}.
- `call_paste_preview`: слайды по прикреплённой презентации — заглушка, итог «из презентации «X»».
- `call_wizard_create`: paste со слайдами — работа «slides» в фоне; manual с презентацией — урок из неё (в фоне,
  план — link_topic); ai с презентацией — список слайдов в задании, картинки через deck_slide_maker.
- `lesson_task(..., deck="")`.

### Task 3: «+ → Презентация…» в уроке
Files: autoprint/app_cmd.py, autoprint/ui/lesson_control.py, autoprint/efir/page/lesson/edit.js,
autoprint/efir/page/app/jobsbox.js
- PICK["deck"]; `call_place_presentation {lesson, after, path}` → {job}; `LessonControl.add_blocks(t, after, blocks)`.
- Пункт меню «Презентация…» (hint «все слайды и заметки докладчика») под «Картинка или слайд…».

### Task 4: шаг 2 мастера в окне
Files: autoprint/efir/page/app/wizard.js, autoprint/efir/page/app/wizard.css (или app.css), tests/test_app_wizard.py
- Материал над карточками; карточки ai / chat / chattext / manual; панели; src=paste → chat; шаг 1: pptx/pdf с окна
  → на шаг 2 прикреплёнными.

### Task 5: выпуск 1.3.3
- __version__, README, полный прогон, сборка, проверка всей ветки, установка владельцу, релиз на форке.
