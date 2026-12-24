from pathlib import Path
import tempfile
import unittest

from score_routing import load_rows, score


class ScoreTests(unittest.TestCase):
    def test_checked_in_cases_are_unique_and_reference_existing_skills(self):
        cases = load_rows(Path(__file__).with_name("routing.jsonl"))
        root = Path(__file__).resolve().parents[1] / "skills"
        self.assertTrue(any(case["expected_primary"] is None for case in cases.values()))
        for case in cases.values():
            expected = case["expected_primary"]
            self.assertTrue(case["prompt"] and case["rationale"] and case["group"])
            if expected is not None:
                self.assertTrue((root / expected / "SKILL.md").is_file())
        predictions = {key: {"primary_skill": case["expected_primary"]} for key, case in cases.items()}
        self.assertEqual(score(cases, predictions)["accuracy"], 1.0)

    def test_errors_and_missing_count_against_full_denominator(self):
        cases = {
            "a": {"group": "one", "expected_primary": "skill"},
            "b": {"group": "one", "expected_primary": None},
            "c": {"group": "one", "expected_primary": "skill"},
            "d": {"group": "two", "expected_primary": "skill"},
            "e": {"group": "two", "expected_primary": None},
            "f": {"group": "two", "expected_primary": None},
        }
        predictions = {
            "a": {"primary_skill": None},
            "b": {"primary_skill": "skill"},
            "c": {"primary_skill": "other-skill"},
            "d": {"primary_skill": "skill"},
            "e": {"primary_skill": None},
        }
        result = score(cases, predictions)
        self.assertEqual(result["accuracy"], 2 / 6)
        self.assertEqual(result["outcomes"], {
            "correct": 2, "false_activation": 1, "missed_activation": 1, "missing": 1, "wrong_skill": 1
        })
        self.assertEqual(result["groups"]["two"], {"correct": 2, "total": 3})

    def test_unknown_and_malformed_predictions_are_rejected(self):
        cases = {"a": {"group": "one", "expected_primary": None}}
        for predictions in ({"extra": {"primary_skill": None}}, {"a": {}}, {"a": {"primary_skill": []}}):
            with self.subTest(predictions=predictions), self.assertRaises(ValueError):
                score(cases, predictions)

    def test_duplicate_ids_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "rows.jsonl"
            path.write_text('{"id":"a"}\n{"id":"a"}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "repeated id"):
                load_rows(path)


if __name__ == "__main__":
    unittest.main()
