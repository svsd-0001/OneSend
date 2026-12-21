"""Offline checks for the observations, the controls and the executable examples."""

import json
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import demo
import replay
from store import charge


class CheckoutTests(unittest.TestCase):
    def test_timeout_traces_match_byte_for_byte(self):
        with patch.object(demo, "charge", wraps=charge) as observe:
            cases = demo.experiment()
        bodies = [args[1] for args, _ in observe.call_args_list]
        self.assertEqual(bodies, [b'{"cents":1200}'] * 11)
        for case in cases[:-1]:
            self.assertEqual(case["calls"], [('{"cents":1200}', "TimeoutError")] * 2)

    def test_loss_matrix(self):
        for first, second, count in [
            ("request", "request", 0),
            ("request", "reply", 1),
            ("reply", "request", 1),
            ("reply", "reply", 2),
        ]:
            with self.subTest(first=first, second=second):
                case = demo.run(((first, second),))
                self.assertEqual(case["rows"], [(n + 1, 1200) for n in range(count)])

    def test_second_connection_sees_the_commit_at_timeout(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "check.db"
            with closing(sqlite3.connect(path)) as writer, closing(sqlite3.connect(path)) as reader:
                writer.execute("CREATE TABLE charges (cents INTEGER NOT NULL)")
                for loss, rows in [("request", []), ("reply", [(1, 37)])]:
                    with self.assertRaises(TimeoutError):
                        charge(writer, b'{"cents":37}', loss)
                    self.assertFalse(writer.in_transaction)
                    self.assertEqual(reader.execute(demo.READ).fetchall(), rows)

    def test_two_approvals_change_only_the_plan(self):
        again = demo.run((("reply", "reply"),))
        twice = demo.run((("reply",), ("reply",)))
        self.assertEqual(again["calls"], twice["calls"])
        self.assertEqual(again["rows"], twice["rows"])
        self.assertEqual(len(again["rows"]), 2)
        self.assertEqual([len(c["plan"]) for c in (again, twice)], [1, 2])

    def test_success_stops_the_retry(self):
        case = demo.run((("none", "reply"),))
        self.assertEqual(case["calls"], [('{"cents":1200}', "OK")])
        self.assertEqual(case["rows"], [(1, 1200)])

    def test_bad_loss_label_fails_closed(self):
        with self.assertRaises(ValueError):
            demo.run((("typo",),))

    def test_verifier_rejects_missing_commit(self):
        cases = demo.experiment()
        cases[3]["rows"].pop()
        with self.assertRaises(RuntimeError):
            demo.verify(cases)

    def test_commands_in_the_replay(self):
        scenes = [replay.output(cmd) for _, cmd, _ in replay.SCENES]
        self.assertIn("USD 24.00", scenes[0])
        self.assertIn("approve a second purchase", scenes[1])
        self.assertIn("def errors(case)", scenes[2])
        self.assertIn("wrong receipts", scenes[3])

    def test_recording_matches_current_commands(self):
        cast = Path(__file__).parent / "assets" / "terminal.cast"
        header, *events = map(json.loads, cast.read_text(encoding="utf-8").splitlines())
        self.assertEqual(header["duration"], 30)
        self.assertTrue(all(kind == "o" and 0 <= t < 30 for t, kind, _ in events))
        captured = "".join(chunk for _, _, chunk in events).replace("\r", "")
        screens = captured.split("\033[2J\033[H")
        self.assertEqual(screens[0], "")
        # Only the original shoot ran the closed module. Compare its
        # output to the public observations, keeping that distinction visible.
        commands = {"python3 check.py --pair": "python3 private.py --restart"}
        self.assertEqual(screens[1:], [
            f"$ {commands.get(cmd, cmd)}\n{replay.output(cmd)}\n"
            for _, cmd, _ in replay.SCENES
        ])

    def test_machine_readable_output(self):
        cases = json.loads(replay.output("python3 demo.py --json"))
        self.assertEqual([len(case["rows"]) for case in cases], [0, 1, 1, 2, 2, 1])
        self.assertEqual(cases[-1]["calls"][0][1], "OK")


if __name__ == "__main__":
    unittest.main()
