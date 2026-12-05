"""Bulk rebuild selection and failure checks, without network or paid recordings."""
import copy
import io
import os
import sys
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools import rebuild_outdated_voice_clips as bulk


def clip(cid, status="stale", variant="now", names=False, diffs=None):
    return dict(id=cid, status=status, binned=status == "binned", variant=variant,
                names=names, diffs=diffs or ["voice"], chars=30, persona="narrator", key="test.line")


class RebuildTests(unittest.TestCase):
    def setUp(self):
        self.rows = [clip("adult"), clip("family", variant="family", names=True),
                     clip("current", "current"), clip("old", "binned")]
        self.posts = []
        self.capture = io.StringIO()

    def api(self, server, route, body=None):
        if body is not None:
            self.posts.append(body)
            old = next(c for c in self.rows if c["id"] == body["id"])
            old.update(status="binned", binned=True)
            return {"ok": True, "clip": "new-" + old["id"]}
        return {"ok": True, "clips": copy.deepcopy(self.rows),
                "totals": {"stale": sum(c["status"] == "stale" for c in self.rows)}}

    def run_bulk(self, **kwargs):
        with patch.object(bulk, "request", side_effect=self.api), redirect_stdout(self.capture):
            return bulk.rebuild("http://localhost", **kwargs)

    def test_preview_never_records(self):
        self.assertEqual(self.run_bulk(), 0)
        self.assertEqual(self.posts, [])
        self.assertIn("CHECK ONLY", self.capture.getvalue())

    def test_only_stale_and_preserve_family_wording(self):
        self.assertEqual(self.run_bulk(apply=True), 0)
        self.assertEqual(self.posts, [{"id": "adult"}, {"id": "family"}])
        self.assertIn("0 outdated clips remain", self.capture.getvalue())

    def test_limit_and_resume(self):
        self.run_bulk(apply=True, limit=1)
        self.assertEqual(self.posts, [{"id": "adult"}])
        self.run_bulk(apply=True)
        self.assertEqual(self.posts, [{"id": "adult"}, {"id": "family"}])

    def test_unresolved_wording_is_left_alone(self):
        self.rows.append(clip("dynamic", names=True, diffs=["wording"]))
        self.assertEqual(self.run_bulk(apply=True), 2)
        self.assertNotIn({"id": "dynamic"}, self.posts)

    def test_error_stops_without_retrying_paid_request(self):
        original = self.api

        def fail(server, route, body=None):
            if body and body["id"] == "family":
                raise RuntimeError("Inworld refused the request")
            return original(server, route, body)

        self.rows.append(clip("later"))
        with patch.object(bulk, "request", side_effect=fail) as req, redirect_stdout(self.capture), redirect_stderr(self.capture):
            self.assertEqual(bulk.main(["--apply"]), 1)
        self.assertEqual(self.posts, [{"id": "adult"}])
        self.assertEqual(req.call_count, 3)
        self.assertIn("Completed clips are kept", self.capture.getvalue())


if __name__ == "__main__":
    unittest.main()
