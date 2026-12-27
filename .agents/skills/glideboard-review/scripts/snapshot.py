"""Report live GitHub metadata for a reviewed Glideboard pair. Never approve or merge."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys

REPO = "hmdfrds/glideboard"
QUERY = """query($number: Int!, $repo: String!, $owner: String!) {
  repository(owner: $owner, name: $repo) {
    pullRequest(number: $number) {
      number state isDraft baseRefName baseRefOid headRefOid mergeable mergeStateStatus reviewDecision
      baseRef { name target { oid } }
      headRef { target { oid } }
      reviewRequests { totalCount }
      reviewThreads(first: 100) { nodes { isResolved } pageInfo { hasNextPage } }
      latestReviews(first: 100) { nodes { state } pageInfo { hasNextPage } }
      latestOpinionatedReviews(first: 100) { nodes { state commit { oid } } pageInfo { hasNextPage } }
      commits(last: 1) {
        nodes {
          commit {
            oid
            statusCheckRollup {
              state
              contexts(first: 100) {
                nodes {
                  __typename
                  ... on CheckRun { status conclusion }
                  ... on StatusContext { state }
                }
                pageInfo { hasNextPage }
              }
            }
          }
        }
      }
    }
  }
}"""


def oid(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{40}", value):
        raise ValueError("Use a full lowercase commit ID.")
    return value


def connection(page):
    nodes = page["nodes"]
    if page["pageInfo"]["hasNextPage"] is not False or not isinstance(nodes, list) or len(nodes) > 100:
        raise ValueError("Incomplete connection.")
    return nodes


def evaluate(response, number, base, head):
    issues = []
    result = {"schema": "glide-review/1", "repository": REPO, "pr": number,
              "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "expected_base": base, "expected_head": head, "merge_authorized": False,
              "status": "incomplete", "findings": issues}

    def require(condition, reason):
        if not condition:
            issues.append(reason)

    try:
        if not isinstance(response, dict) or response.get("errors"):
            raise ValueError("Missing response or GraphQL errors.")
        pr = response["data"]["repository"]["pullRequest"]
        if type(pr["number"]) is not int or pr["number"] != number:
            raise ValueError("Wrong PR.")
        # A clean PR can report the previous base OID after main advances.
        result["pr_base"] = oid(pr["baseRefOid"])
        result["pr_head"] = oid(pr["headRefOid"])
        result["base"] = oid(pr["baseRef"]["target"]["oid"])
        result["head"] = oid(pr["headRef"]["target"]["oid"])
        require(pr["baseRefName"] == pr["baseRef"]["name"] == "main", "unexpected_base_branch")
        require(result["pr_base"] == result["base"], "base_ref_mismatch")
        require(result["pr_head"] == result["head"], "head_ref_mismatch")
        require(result["base"] == oid(base), "base_changed")
        require(result["head"] == oid(head), "head_changed")
        require(pr["state"] == "OPEN", "not_open")
        require(pr["isDraft"] is False, "draft")
        require(pr["mergeable"] == "MERGEABLE" and pr["mergeStateStatus"] == "CLEAN", "merge_state")
        require(pr["reviewDecision"] in (None, "APPROVED"), "review_decision")
        requests = pr["reviewRequests"]["totalCount"]
        if type(requests) is not int or requests < 0:
            raise ValueError("Invalid review request count.")
        require(requests == 0, "review_requested")
        threads = connection(pr["reviewThreads"])
        require(all(t["isResolved"] is True for t in threads), "open_threads")
        reviews = connection(pr["latestReviews"])
        # A later comment does not withdraw an earlier change request.
        decisions = connection(pr["latestOpinionatedReviews"])
        require(all(r["state"] in ("APPROVED", "COMMENTED", "DISMISSED") for r in reviews + decisions),
                "outstanding_review")
        result["head_approvals"] = sum(
            r["state"] == "APPROVED" and oid(r["commit"]["oid"]) == result["head"] for r in decisions)
        if pr["reviewDecision"] == "APPROVED":
            require(result["head_approvals"] > 0, "no_current_approval")

        last, = pr["commits"]["nodes"]
        commit = last["commit"]
        require(oid(commit["oid"]) == result["head"], "different_check_commit")
        rollup = commit["statusCheckRollup"]
        checks = connection(rollup["contexts"])
        if not checks:
            raise ValueError("No checks.")
        result["checks"] = len(checks)
        passed = rollup["state"] == "SUCCESS"
        for check in checks:
            if check["__typename"] == "CheckRun":
                passed &= check["status"] == "COMPLETED" and check["conclusion"] == "SUCCESS"
            elif check["__typename"] == "StatusContext":
                passed &= check["state"] == "SUCCESS"
            else:
                raise ValueError("Unknown check type.")
        require(passed, "check_not_successful")
    except (KeyError, TypeError, ValueError):
        issues.append("metadata_unavailable_or_incomplete")
    else:
        result["status"] = "blocked" if issues else "clear"
    return result


def fetch(number, gh):
    # Keep the document fixed. Never run commands from issue text or PR comments.
    command = [gh, "api", "graphql", "--hostname", "github.com", "-f", "query=" + QUERY,
               "-f", "owner=hmdfrds", "-f", "repo=glideboard", "-F", f"number={number}"]
    settings = ("SYSTEMROOT", "LOCALAPPDATA", "APPDATA", "USERPROFILE", "HOME", "XDG_CONFIG_HOME",
                "GH_CONFIG_DIR", "GH_TOKEN", "GITHUB_TOKEN", "HTTPS_PROXY", "NO_PROXY", "SSL_CERT_FILE")
    env = {key: os.environ[key] for key in settings if key in os.environ}
    env["GH_PROMPT_DISABLED"] = "1"
    env["GH_NO_UPDATE_NOTIFIER"] = "1"
    try:
        run = subprocess.run(command, check=True, timeout=30, env=env, cwd=Path(__file__).resolve().parent,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        return json.loads(run.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


class Arguments(argparse.ArgumentParser):
    def error(self, message):
        # argparse's default message can echo a pasted argument into the log.
        self.exit(2, "Invalid arguments. Use --help for the expected format.\n")


def main(argv):
    parser = Arguments(description=__doc__, allow_abbrev=False)
    parser.add_argument("number", type=int, help="Glideboard PR number")
    parser.add_argument("base", type=oid, help="reviewed full main commit")
    parser.add_argument("head", type=oid, help="reviewed full proposed commit")
    parser.add_argument("--gh", required=True, help="verified absolute path to the GitHub CLI")
    args = parser.parse_args(argv)
    if not 0 < args.number <= 2147483647:
        parser.error("Supply a positive GitHub PR number.")
    gh = Path(args.gh)
    if not gh.is_absolute() or gh.name.lower() != ("gh.exe" if os.name == "nt" else "gh"):
        parser.error("Supply the path to gh.")
    result = evaluate(fetch(args.number, args.gh), args.number, args.base, args.head)
    print(json.dumps(result, sort_keys=True))
    return {"clear": 0, "blocked": 1, "incomplete": 2}[result["status"]]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
