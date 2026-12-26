"""Checks on observations and on deliberately corrupted copies."""

import copy
import unittest

import check
from verdict import errors


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid = check.load("sweep")
        cls.pairs = check.load("restart")

    def test_all_eight_call_partitions(self):
        self.assertEqual(check.check_grid(self.grid), (4140, 33120, 17007, 17007, 0, 0, 0))

    def test_shape_of_the_partition_set(self):
        self.assertFalse(check.canonical("ABBADBCB"))  # D opens before C
        self.assertFalse(check.canonical("BBBBBBBB"))
        self.assertFalse(check.canonical("AAA"))
        self.assertTrue(check.canonical("ABCDAABC"))
        self.assertEqual(check.partitions(8), 4140)

    def test_same_size_but_repeated_pattern(self):
        with self.assertRaises(ValueError):
            check.check_grid([self.grid[0], *self.grid[:-1]])

    def test_truncated_export(self):
        with self.assertRaises(ValueError):
            check.check_grid(self.grid[:-1])

    def test_same_total_wrong_purchase(self):
        case = copy.deepcopy(self.pairs[1])
        case["rows"][1][0] = "A"
        self.assertEqual(sum(c for _, c in case["rows"]), 2400)
        self.assertEqual(errors(case), (1, 1, 1))
        with self.assertRaises(ValueError):
            check.check_pairs([self.pairs[0], case, self.pairs[2]])

    def test_matching_receipts_cannot_move_a_later_charge_before_restart(self):
        pairs = copy.deepcopy(self.pairs)
        case = pairs[1]  # AB
        case["rows"].reverse()
        case["receipts"] = {"B": 1, "A": 2}
        # Even the per-approval counts and the receipt numbers agree.
        self.assertEqual(errors(case), (0, 0, 0))
        with self.assertRaisesRegex(ValueError, "First commit"):
            check.check_pairs(pairs)

    def test_first_commit_in_eight_call_sweep(self):
        original = next(c for c in self.grid if c["calls"] == "ABCDEFGH")
        case = copy.deepcopy(original)
        case["rows"][0], case["rows"][1] = case["rows"][1], case["rows"][0]
        case["receipts"] = {row[0]: i for i, row in enumerate(case["rows"], 1)}
        self.assertEqual(errors(case), (0, 0, 0))
        with self.assertRaisesRegex(ValueError, "First commit"):
            check.check_grid([case if c is original else c for c in self.grid])

    def test_missing_first_commit(self):
        with self.assertRaisesRegex(ValueError, "First commit"):
            check.check_case(dict(self.pairs[0], rows=[]))

    def test_swapped_receipts(self):
        case = copy.deepcopy(self.pairs[1])
        case["receipts"] = {"A": 2, "B": 1}
        self.assertEqual(errors(case), (0, 0, 2))
        with self.assertRaises(ValueError):
            check.check_pairs([self.pairs[0], case, self.pairs[2]])

    def test_correct_label_but_wrong_amount(self):
        case = copy.deepcopy(self.grid[0])
        case["rows"][0][1] = 1199
        with self.assertRaises(ValueError):
            check.check_case(case)

    def test_blind_retry_and_new_purchase(self):
        check.check_pairs(self.pairs)
        self.assertEqual([len(c["blind"]) for c in self.pairs], [2, 2, 3])
        self.assertEqual([len(c["rows"]) for c in self.pairs], [1, 2, 2])

    def test_unknown_and_protected_replay_are_separate(self):
        unknown = check.load("unknown")
        covered = check.load("covered")
        check.check_limits(unknown, covered)
        unknown[0]["status"] = "applied"
        with self.assertRaises(ValueError):
            check.check_limits(unknown, covered)


if __name__ == "__main__":
    unittest.main()
