"""1.3.3 — по отзыву коллеги: меню «+» (вставить блок) читается — подсказка не налезает на название и не мельчит.
Без окон на экране.

    python tests/test_v133.py
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apphelp import AppPage, pump  # noqa: E402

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
