# Agent rules for this repository

Adding a report:

1. Check it is not already listed: `grep -n -i "<model name>" README.md`.
2. Open one issue per report with the "Add a report" form fields (`### Report title`, `### Source link` with exactly one link, `### Category`, `### Why add it?`).
3. On a branch, add one row (newest first in its section), bump the `reports-N` badge, and update the Contents counts of its section and parent section.
4. Run `python3 scripts/check_readme.py` and `python3 -m unittest discover -s tests`; both must pass.
5. Open one PR per report whose body contains `Closes #N` for that issue. Several reports means several issues and several PRs.

The row's title must be the report title exactly, identical to the issue's Report title; CI (`scripts/check_pr.py`) compares them, along with the link.
