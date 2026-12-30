import json
import sqlite3
import unittest

from api.scripts.prepare_interlinear import (
    attach, groups, pending_chapters, request, segments, slots, store_orwell, validate,
)


class InterlinearTests(unittest.TestCase):
    def test_only_requested_untranslated_sections_are_prepared(self):
        book = [dict(name=f"Chapter {i}", rows=[dict(id=1, text="A word")]) for i in range(1, 8)]
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        store_orwell(db, book)
        previous = json.loads(db.execute("SELECT chapter FROM orwell WHERE id=1").fetchone()[0])
        previous["rows"][0].update(natural_ru="Слово", glosses=["", "слово"])
        db.execute("UPDATE orwell SET chapter=? WHERE id=1", (json.dumps(previous),))
        self.assertEqual(list(pending_chapters(db, book, [1, 4, 5, 6])), [4, 5, 6])
        book[3]["rows"][0]["text"] = "Different edition"
        with self.assertRaises(ValueError):
            pending_chapters(db, book, [4])

    def test_occurrences_are_separate_and_articles_do_not_shift_glosses(self):
        rows = [dict(id=4, text="Watch the watch!")]
        keys = ["4:ru", "4.0:Watch", "4.2:watch"]
        self.assertEqual(list(slots(rows, False)), keys)
        body = request(rows, False)
        self.assertEqual(body["text"]["format"]["schema"]["required"], keys)
        data = dict(zip(keys, ["Следи за часами!", "следи", "часы"]))
        with self.assertRaises(ValueError):
            validate(rows, False, {"4:ru": "Следи за часами!"})
        attach(rows, False, validate(rows, False, data))
        self.assertEqual(rows[0]["glosses"], ["следи", "", "часы"])
        self.assertEqual(rows[0]["natural_ru"], "Следи за часами!")

    def test_french_keeps_existing_translation_and_positions(self):
        rows = [dict(id=1, text="La gare !", natural_ru="Вокзал!")]
        data = validate(rows, True, {"1.1:gare": "вокзал"})
        attach(rows, True, data)
        self.assertEqual(rows[0]["glosses"], ["", "вокзал", ""])
        self.assertEqual(rows[0]["natural_ru"], "Вокзал!")

    def test_bounded_requests_do_not_drop_words(self):
        text = "One. " + "many words, " * 152 + "last."
        rows = [dict(id=i, text=part) for i, part in enumerate(segments(text))]
        self.assertEqual(" ".join(row["text"] for row in rows), text)
        for group in groups(rows):
            self.assertLessEqual(len(list(slots(group, False))), 96)
