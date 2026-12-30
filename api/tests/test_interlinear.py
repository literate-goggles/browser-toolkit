import unittest

from api.scripts.prepare_interlinear import attach, groups, request, segments, slots, validate


class InterlinearTests(unittest.TestCase):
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
