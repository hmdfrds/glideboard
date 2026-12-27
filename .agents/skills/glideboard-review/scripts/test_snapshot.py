"""Offline controls for a single reviewed revision of a fictional pull request."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from snapshot import evaluate, main


NUMBER, BASE, HEAD, OTHER = 75, "a" * 40, "b" * 40, "c" * 40
HERE = Path(__file__).resolve().parent
GH = str(HERE / "mock tools" / ("gh.exe" if os.name == "nt" else "gh"))


def page(*nodes):
    return {"nodes": list(nodes), "pageInfo": {"hasNextPage": False}}


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        environment = patch.dict(os.environ, {"GH_TOKEN": "synthetic-token", "PATH": "mock-path",
                                             "UNRELATED_CREDENTIAL": "private-canary"}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)
        self.check = {"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "SUCCESS"}
        self.rollup = {"state": "SUCCESS", "contexts": page(self.check)}
        self.commit = {"oid": HEAD, "statusCheckRollup": self.rollup}
        self.pull = {
            "number": NUMBER, "state": "OPEN", "isDraft": False,
            "baseRefName": "main", "baseRefOid": BASE, "headRefOid": HEAD,
            "baseRef": {"name": "main", "target": {"oid": BASE}},
            "headRef": {"target": {"oid": HEAD}},
            "mergeable": "MERGEABLE", "mergeStateStatus": "CLEAN",
            "reviewDecision": None, "reviewRequests": {"totalCount": 0},
            "reviewThreads": page(), "latestReviews": page(), "latestOpinionatedReviews": page(),
            "commits": {"nodes": [{"commit": self.commit}]},
        }
        self.response = {"data": {"repository": {"pullRequest": self.pull}}}

    def assert_status(self, expected):
        result = evaluate(self.response, NUMBER, BASE, HEAD)
        self.assertIs(result["merge_authorized"], False)
        self.assertEqual(result["status"], expected)

    def test_clear_metadata_still_requires_manual_review(self):
        self.assert_status("clear")

    def test_blockers_even_with_clean_merge_state(self):
        for field, value in [
            ("baseRefOid", OTHER),
            ("isDraft", True), ("reviewRequests", {"totalCount": 1}),
            ("reviewThreads", page({"isResolved": False})),
            ("reviewDecision", "REVIEW_REQUIRED"),
            ("latestReviews", page({"state": "CHANGES_REQUESTED", "commit": {"oid": HEAD}})),
        ]:
            with self.subTest(field=field), patch.dict(self.pull, {field: value}):
                self.assert_status("blocked")

    def test_checks_belong_to_another_commit(self):
        self.commit["oid"] = OTHER
        self.assert_status("blocked")

    def test_successful_rollup_cannot_hide_failed_or_skipped_work(self):
        for conclusion in ["FAILURE", "SKIPPED"]:
            with self.subTest(conclusion=conclusion):
                self.check["conclusion"] = conclusion
                self.assert_status("blocked")

    def test_no_checks(self):
        self.rollup["contexts"] = page()
        self.assert_status("incomplete")

    def test_truncated_evidence(self):
        for name in ["reviewThreads", "latestReviews", "latestOpinionatedReviews", "contexts"]:
            connection = self.rollup[name] if name == "contexts" else self.pull[name]
            with self.subTest(connection=name), patch.dict(connection["pageInfo"], hasNextPage=True):
                self.assert_status("incomplete")

    def test_missing_data(self):
        self.response["data"] = None
        self.assert_status("incomplete")

    def test_count_and_page_bounds(self):
        self.pull["reviewThreads"] = page(*[{"isResolved": True}] * 100)
        self.assert_status("clear")
        self.pull["reviewRequests"]["totalCount"] = False
        self.assert_status("incomplete")
        self.pull["reviewRequests"]["totalCount"] = 0
        self.pull["reviewThreads"]["nodes"].append({"isResolved": True})
        self.assert_status("incomplete")

    def test_missing_nullable_field_differs_from_explicit_null(self):
        del self.pull["reviewDecision"]
        self.assert_status("incomplete")

    def test_graphql_error_even_with_complete_data(self):
        self.response["errors"] = [{"message": "Partial query result"}]
        self.assert_status("incomplete")

    def test_wrong_pull_request(self):
        self.pull["number"] += 1
        self.assert_status("incomplete")

    def test_approval_must_match_reviewed_head(self):
        review = {"state": "APPROVED", "commit": {"oid": OTHER}}
        self.pull.update(reviewDecision="APPROVED", latestOpinionatedReviews=page(review))
        self.assert_status("blocked")
        review["commit"]["oid"] = HEAD
        self.assert_status("clear")

    def test_later_comment_cannot_erase_a_review_decision(self):
        self.pull["latestReviews"] = page({"state": "COMMENTED"})
        self.assert_status("clear")
        decision = {"state": "CHANGES_REQUESTED", "commit": {"oid": HEAD}}
        self.pull["latestOpinionatedReviews"] = page(decision)
        self.assert_status("blocked")
        decision["state"] = "APPROVED"
        self.pull["reviewDecision"] = "APPROVED"
        self.assert_status("clear")

    def test_moved_head_keeps_approvals_bound_to_live_commit(self):
        live = HEAD[:-1] + "a"
        self.pull["headRef"]["target"]["oid"] = live
        self.commit["oid"] = live
        review = {"state": "APPROVED", "commit": {"oid": live}}
        self.pull.update(headRefOid=live, reviewDecision="APPROVED", latestOpinionatedReviews=page(review))
        result = evaluate(self.response, NUMBER, BASE, HEAD)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["findings"], ["head_changed"])
        self.assertEqual(result["head_approvals"], 1)
        review["commit"]["oid"] = HEAD
        result = evaluate(self.response, NUMBER, BASE, HEAD)
        self.assertEqual(result["head_approvals"], 0)
        self.assertIn("no_current_approval", result["findings"])

    def test_clean_pull_request_can_keep_previous_base_after_main_moves(self):
        self.pull["baseRef"]["target"]["oid"] = OTHER
        for expected in [BASE, OTHER]:
            result = evaluate(self.response, NUMBER, expected, HEAD)
            self.assertEqual(result["status"], "blocked")
            self.assertEqual((result["base"], result["pr_base"]), (OTHER, BASE))
            self.assertIn("base_ref_mismatch", result["findings"])
            self.assertEqual("base_changed" in result["findings"], expected == BASE)
        self.pull["baseRefOid"] = OTHER
        self.assertEqual(evaluate(self.response, NUMBER, OTHER, HEAD)["status"], "clear")

    def test_head_branch_move_invalidates_old_checks_and_approval(self):
        review = {"state": "APPROVED", "commit": {"oid": HEAD}}
        self.pull.update(reviewDecision="APPROVED", latestOpinionatedReviews=page(review))
        self.pull["headRef"]["target"]["oid"] = OTHER
        result = evaluate(self.response, NUMBER, BASE, HEAD)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["head_approvals"], 0)
        self.assertIn("head_ref_mismatch", result["findings"])
        self.assertIn("different_check_commit", result["findings"])

    def test_deleted_or_incomplete_refs(self):
        for name in ["baseRef", "headRef"]:
            for value in [None, {"target": None}, {"target": {"oid": "short"}}]:
                with self.subTest(ref=name, value=value), patch.dict(self.pull, {name: value}):
                    self.assert_status("incomplete")

    def test_hold_closed_wrong_branch_conflict_or_unknown(self):
        for name, value in [("state", "MERGED"), ("baseRefName", "other"),
                            ("mergeable", "CONFLICTING"), ("mergeStateStatus", "UNKNOWN")]:
            with self.subTest(name=name), patch.dict(self.pull, {name: value}):
                self.assert_status("blocked")

    def test_mixed_checks_and_unknown_sources(self):
        context = {"__typename": "StatusContext", "state": "SUCCESS"}
        self.rollup["contexts"] = page(self.check, context)
        self.assert_status("clear")
        context["state"] = "PENDING"
        self.assert_status("blocked")
        context["__typename"] = "Other"
        self.assert_status("incomplete")

    def test_malformed_or_absent_checks(self):
        for change in [None, {}, {"state": "SUCCESS", "contexts": page(None)}]:
            with self.subTest(change=change), patch.dict(self.commit, statusCheckRollup=change):
                self.assert_status("incomplete")

    def run_command(self, expected):
        output = StringIO()
        errors = StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            self.assertEqual(main([str(NUMBER), BASE, HEAD, "--gh", GH]), expected)
        self.assertEqual(errors.getvalue(), "")
        self.assertNotIn("private-canary", output.getvalue())
        self.assertNotIn("synthetic-token", output.getvalue())
        result = json.loads(output.getvalue())
        self.assertIs(result["merge_authorized"], False)
        return result

    @patch("snapshot.subprocess.run")
    def test_single_read_only_request_and_stale_base(self, run):
        self.pull["baseRef"]["target"]["oid"] = OTHER
        self.pull.update(baseRefOid=OTHER, body="private-canary")
        run.return_value.stdout = json.dumps(self.response).encode()
        result = self.run_command(1)
        self.assertEqual(result["findings"], ["base_changed"])
        run.assert_called_once()
        command, = run.call_args.args
        self.assertEqual(command[:6], [GH, "api", "graphql", "--hostname", "github.com", "-f"])
        self.assertTrue(command[6].startswith("query=query("))
        self.assertNotIn("mutation", command[6])
        self.assertEqual(command[7:], ["-f", "owner=hmdfrds", "-f", "repo=glideboard",
                                       "-F", f"number={NUMBER}"])
        options = run.call_args.kwargs
        self.assertEqual(options["cwd"], HERE)
        self.assertEqual(options["env"]["GH_TOKEN"], "synthetic-token")
        self.assertNotIn("UNRELATED_CREDENTIAL", options["env"])
        self.assertNotIn("PATH", options["env"])
        self.assertIs(options.get("shell", False), False)
        self.assertIs(options["stderr"], subprocess.DEVNULL)
        self.assertEqual(options["env"]["GH_PROMPT_DISABLED"], "1")
        self.pull["baseRef"]["target"]["oid"] = BASE
        self.pull["baseRefOid"] = BASE
        run.return_value.stdout = json.dumps(self.response).encode()
        self.assertEqual(self.run_command(0)["status"], "clear")

    @patch("snapshot.subprocess.run")
    def test_network_auth_and_invalid_json_never_leak_evidence(self, run):
        for error in [OSError("private-canary"), subprocess.TimeoutExpired("private-canary", 30),
                      subprocess.CalledProcessError(1, "private-canary"), None]:
            with self.subTest(error=error):
                run.side_effect = error
                run.return_value.stdout = b"private-canary"
                self.assertEqual(self.run_command(2)["status"], "incomplete")

    @patch("snapshot.subprocess.run")
    def test_refuse_invalid_pr_and_partial_ids_before_lookup(self, run):
        invalid = [["0", BASE, HEAD], ["2147483648", BASE, HEAD], ["1", BASE[:8], HEAD],
                   ["1", BASE, "private-canary"], ["1", BASE, HEAD.upper()]]
        cases = [items + ["--gh", GH] for items in invalid]
        for value in ["gh", "./gh", str(HERE / "private-canary")]:
            cases.append(["1", BASE, HEAD, "--gh", value])
        for arguments in cases:
            output = StringIO()
            with self.subTest(arguments=arguments), redirect_stdout(output), redirect_stderr(output):
                with self.assertRaises(SystemExit) as caught:
                    main(arguments)
                self.assertEqual(caught.exception.code, 2)
                self.assertNotIn("private-canary", output.getvalue())
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
