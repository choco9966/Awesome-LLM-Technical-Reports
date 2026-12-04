#!/usr/bin/env python3
"""Check README.md: counts, row format, ordering, tags and duplicates.

Usage: python3 scripts/check_readme.py [README.md]
Exits 1 and lists every problem found.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from readme_lib import NO_DATE, Readme, is_arxiv, normalize_url, valid_date  # noqa: E402

FULLY_OPEN_SECTION = "Fully Open LLMs"


def check(text):
    """Return a list of error strings (empty when the README is valid)."""
    readme = Readme(text)
    errors = []

    def err(row, msg):
        errors.append("line %d: %s\n    %s" % (row.line_no, msg, row.line.strip()))

    # Row format, tags, ordering.
    seen_models, seen_urls = {}, {}
    last_date = {}
    for row in readme.rows:
        if len(row.cells) != 3:
            err(row, "row must have 3 columns (Date | Model | Report), found %d" % len(row.cells))
            continue
        if row.date != NO_DATE and not valid_date(row.date):
            err(row, "date must be YYYY-MM-DD, YYYY-MM or %s, got %r" % (NO_DATE, row.date))
        if not row.model:
            err(row, "model name is empty")
        if row.url is None:
            err(row, "report column must be a markdown link [Title](https://...)")
            continue

        tags = row.tags
        if "📄" in tags and "📝" in tags:
            err(row, "use either 📄 (PDF) or 📝 (blog), not both")
        if is_arxiv(row.url) and ("📄" in tags or "📝" in tags):
            err(row, "arXiv links must not carry 📄 or 📝")
        if not is_arxiv(row.url) and not ("📄" in tags or "📝" in tags):
            err(row, "non-arXiv links need 📄 (official PDF) or 📝 (blog / docs)")
        if "🔓" in tags and row.section == FULLY_OPEN_SECTION:
            err(row, "🔓 is only for fully open reports outside the Fully Open section")

        key = (row.section, row.subsection)
        prev = last_date.get(key)
        if row.date == NO_DATE:
            last_date[key] = NO_DATE
        elif valid_date(row.date):
            if prev == NO_DATE:
                err(row, "rows without a date (%s) go at the end of the table" % NO_DATE)
            elif prev is not None and row.date > prev:
                err(row, "not newest first: %s comes after %s" % (row.date, prev))
            else:
                last_date[key] = row.date

        url_key = normalize_url(row.url)
        if url_key in seen_urls:
            err(row, "duplicate report link (also on line %d)" % seen_urls[url_key])
        else:
            seen_urls[url_key] = row.line_no
        model_key = row.model.lower()
        if model_key in seen_models:
            err(row, "duplicate model name (also on line %d)" % seen_models[model_key])
        else:
            seen_models[model_key] = row.line_no

    # Badge.
    total = len(readme.rows)
    if readme.badge is None:
        errors.append("badge: reports-N badge not found")
    elif readme.badge != total:
        errors.append("badge: says %d reports, the tables have %d" % (readme.badge, total))

    # Table of contents counts.
    for title in readme.report_headings:
        actual = readme.count(title)
        if title not in readme.toc:
            errors.append("contents: section %r (%d reports) is missing from Contents" % (title, actual))
        elif readme.toc[title] is None:
            errors.append("contents: %r needs a count, it has %d reports" % (title, actual))
        elif readme.toc[title] != actual:
            errors.append("contents: %r says (%d), the section has %d" % (title, readme.toc[title], actual))
    for title, count in readme.toc.items():
        if count is not None and title not in readme.report_headings:
            errors.append("contents: %r has a count (%d) but no report table" % (title, count))

    return errors


def main(argv):
    path = argv[1] if len(argv) > 1 else "README.md"
    with open(path, encoding="utf-8") as f:
        text = f.read()
    errors = check(text)
    if errors:
        print("%s: %d problem(s)" % (path, len(errors)))
        for e in errors:
            print("- " + e)
        return 1
    readme = Readme(text)
    print("%s: OK (%d reports)" % (path, len(readme.rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
