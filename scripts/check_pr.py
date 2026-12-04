#!/usr/bin/env python3
"""Check that a pull request adds at most one report, tied to one issue.

Rules (see README "Contributing"):
  - A PR adds at most one report row. PRs that add none (fixes, tooling) pass.
  - A PR that adds a report closes exactly one issue (`Closes #N`).
  - That issue was opened with the "Add a report" form, has exactly one
    source link, and its link and title match the added row.

Usage:
  python3 scripts/check_pr.py --base BASE_README --head README.md \
      --pr-body PR_BODY_FILE (--issue-body ISSUE_BODY_FILE | --repo OWNER/NAME)
With --repo, the issue body is fetched with the `gh` CLI.
"""

import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from readme_lib import Readme, normalize_url  # noqa: E402

CLOSING = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+#(\d+)\b", re.IGNORECASE)
URL = re.compile(r"https?://[^\s)>\]]+")


def strip_comments(text):
    return re.sub(r"<!--.*?-->", "", text or "", flags=re.DOTALL)


def closing_issues(pr_body):
    return sorted({int(n) for n in CLOSING.findall(strip_comments(pr_body))})


def form_field(issue_body, label):
    """Return the text under `### label` in an issue-form body, or None."""
    m = re.search(r"^###\s+%s\s*$(.*?)(?=^###\s|\Z)" % re.escape(label),
                  issue_body or "", flags=re.MULTILINE | re.DOTALL)
    return m.group(1).strip() if m else None


def added_rows(base_text, head_text):
    base_urls = set(Readme(base_text).urls())
    return [row for key, row in Readme(head_text).urls().items() if key not in base_urls]


def check(base_text, head_text, pr_body, issue_body_for):
    """Return (errors, notes). issue_body_for(n) returns the body of issue #n."""
    errors, notes = [], []
    added = added_rows(base_text, head_text)
    if not added:
        notes.append("PR adds no report rows; one-report-per-issue check skipped.")
        return errors, notes
    if len(added) > 1:
        errors.append("PR adds %d reports; one report per issue and per PR:\n%s" % (
            len(added), "\n".join("    line %d: %s" % (r.line_no, r.model) for r in added)))
        return errors, notes

    row = added[0]
    notes.append("Added report: %s (line %d)" % (row.model, row.line_no))
    issues = closing_issues(pr_body)
    if len(issues) != 1:
        errors.append("PR body must close exactly one issue (`Closes #N`), found %s" % (
            ", ".join("#%d" % n for n in issues) if issues else "none"))
        return errors, notes

    number = issues[0]
    body = issue_body_for(number)
    title = form_field(body, "Report title")
    source = form_field(body, "Source link")
    if title is None or source is None:
        errors.append("issue #%d was not opened with the \"Add a report\" form "
                      "(missing Report title / Source link)" % number)
        return errors, notes
    links = URL.findall(source)
    if len(links) != 1:
        errors.append("issue #%d must have exactly one source link, found %d" % (number, len(links)))
        return errors, notes
    if normalize_url(links[0]) != normalize_url(row.url):
        errors.append("issue #%d links %s, but the added row links %s" % (number, links[0], row.url))
    if " ".join(title.split()) != " ".join((row.title or "").split()):
        errors.append("issue #%d title %r does not match the added row title %r" % (number, title, row.title))
    return errors, notes


def gh_issue_body(repo):
    def fetch(number):
        out = subprocess.run(
            ["gh", "issue", "view", str(number), "--repo", repo, "--json", "body"],
            check=True, capture_output=True, text=True).stdout
        return json.loads(out)["body"]
    return fetch


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--base", required=True, help="README.md of the base branch")
    p.add_argument("--head", required=True, help="README.md of the PR")
    p.add_argument("--pr-body", required=True, help="file with the PR description")
    src = p.add_mutually_exclusive_group()
    src.add_argument("--issue-body", help="file with the linked issue's body")
    src.add_argument("--repo", help="OWNER/NAME, to fetch the issue with gh")
    a = p.parse_args(argv)

    if a.issue_body:
        issue_text = read(a.issue_body)
        issue_body_for = lambda n: issue_text  # noqa: E731
    elif a.repo:
        issue_body_for = gh_issue_body(a.repo)
    else:
        issue_body_for = lambda n: None  # noqa: E731

    errors, notes = check(read(a.base), read(a.head), read(a.pr_body), issue_body_for)
    for n in notes:
        print(n)
    if errors:
        print("%d problem(s):" % len(errors))
        for e in errors:
            print("- " + e)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
