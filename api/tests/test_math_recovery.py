import sqlite3
import unittest

from api.scripts.math_recovery import LINEAR, STATISTICS, groups, scan_positions


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(
            "CREATE TABLE exercise(id,book,ref); CREATE TABLE recovery(id,book);"
        )

    def test_scan_stops_before_hints(self):
        rows = list(scan_positions())
        self.assertEqual(len({n for _, n, _, _ in rows}), 530)
        self.assertEqual(max(end for *_, end in rows), 134)
        self.assertEqual(rows[-1][1], "6.31")

    def test_section_numbers_restart_and_solutions_are_excluded(self):
        toc = [
            [1, "Matrices", 1],
            [2, "Review Problems", 1],
            [2, "More", 3],
            [2, "Review Problems", 4],
            [1, "Other", 5],
        ]
        texts = dict.fromkeys(range(1, 352), "")
        texts.update({1: "1. Task", 4: "1. Other task", 324: "Solutions\n1. Answer"})
        self.db.execute("INSERT INTO exercise VALUES('old',?,'PDF 2 · № 1')", (LINEAR,))
        rows = list(groups(self.db, LINEAR, toc, texts))
        self.assertEqual([r["n"] for r in rows], [4])

    def test_missing_targets_include_context_and_avoid_second_charge(self):
        texts = {
            1: "(2.5)\nFIGURE 2.3.",
            2: "Ex. 2.1 Derive (2.5)\nEx. 2.2 Answer",
            3: "Ex. 2.3 Look",
            4: "at Figure 2.3",
        }
        self.db.execute(
            "INSERT INTO recovery VALUES(?,?)", (STATISTICS + "::2.2", STATISTICS)
        )
        rows = list(groups(self.db, STATISTICS, [], texts))
        self.assertEqual([r["numbers"] for r in rows], [["2.1"], ["2.3"]])
        self.assertEqual(rows[1]["pages"], [3, 4, 1])
        self.assertIn(1, rows[0]["pages"])
