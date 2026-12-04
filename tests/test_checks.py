import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import check_pr  # noqa: E402
import check_readme  # noqa: E402

A = "| 2026-05-01 | Alpha | [Alpha Technical Report](https://arxiv.org/abs/2605.00001) |"
B = "| 2026-03-01 | Beta 📄 | [Beta Report](https://example.com/beta.pdf) |"
C = "| 2025-01-01 | Gamma | [Gamma: A Model](https://arxiv.org/abs/2501.00003) |"
K = "| 2024-02-02 | Kappa | [Kappa Report](https://arxiv.org/abs/2402.00004) |"
NEW = "| 2026-06-01 | Delta | [Delta Technical Report](https://arxiv.org/abs/2606.00005) |"
NEW2 = "| 2026-06-02 | Epsilon | [Epsilon Report](https://arxiv.org/abs/2606.00006) |"
HEADER = "| Date | Model | Report |\n| --- | --- | --- |"


def make_readme(general=(A, B, C), korean=(K,), badge=None, toc=None):
    general, korean = list(general), list(korean)
    total = len(general) + len(korean)
    toc = toc or {}
    return "\n".join([
        "# List",
        "",
        "![Reports](https://img.shields.io/badge/reports-%d-blue)" % (total if badge is None else badge),
        "",
        "## Contents",
        "",
        "- [General-Purpose LLMs](#general-purpose-llms) (%d)" % toc.get("general", len(general)),
        "- [Language-Specific LLMs](#language-specific-llms) (%d)" % toc.get("lang", len(korean)),
        "  - [🇰🇷 Korean](#-korean) (%d)" % toc.get("korean", len(korean)),
        "- [Surveys](#surveys)",
        "",
        "## General-Purpose LLMs",
        "",
        HEADER,
    ] + general + [
        "",
        "## Language-Specific LLMs",
        "",
        "### 🇰🇷 Korean",
        "",
        HEADER,
    ] + korean + [
        "",
        "## Surveys",
        "",
        "| Date | Paper |",
        "| --- | --- |",
        "| 2024-01-01 | [A Survey](https://arxiv.org/abs/2401.00009) |",
        "",
        "## Contributing",
        "",
        "```markdown",
        "| YYYY-MM-DD | Model | [Original Report Title](https://arxiv.org/abs/XXXX.XXXXX) |",
        "```",
        "",
    ])


def issue_body(title, link):
    return ("### Report title\n\n%s\n\n### Source link\n\n%s\n\n"
            "### Category\n\nGeneral-Purpose\n\n### Why add it?\n\n- reasons\n" % (title, link))


class CheckReadmeTest(unittest.TestCase):
    def errors(self, text):
        return check_readme.check(text)

    def assertError(self, text, fragment):
        errs = self.errors(text)
        self.assertTrue(any(fragment in e for e in errs), "%r not in %r" % (fragment, errs))

    def test_valid_readme_passes(self):
        self.assertEqual(self.errors(make_readme()), [])

    def test_repository_readme_passes(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            self.assertEqual(check_readme.check(f.read()), [])

    def test_badge_must_match_rows(self):
        self.assertError(make_readme(badge=5), "badge: says 5 reports, the tables have 4")

    def test_section_count_must_match(self):
        self.assertError(make_readme(toc={"general": 2}), "'General-Purpose LLMs' says (2), the section has 3")

    def test_parent_count_includes_subsections(self):
        self.assertError(make_readme(toc={"lang": 3}), "'Language-Specific LLMs' says (3), the section has 1")

    def test_subsection_count_must_match(self):
        self.assertError(make_readme(toc={"korean": 0}), "'🇰🇷 Korean' says (0), the section has 1")

    def test_surveys_and_code_blocks_are_not_counted(self):
        # make_readme has a survey row and an example row in a code block; badge counts 4.
        self.assertEqual(self.errors(make_readme()), [])

    def test_newest_first(self):
        self.assertError(make_readme(general=(B, A, C)), "not newest first: 2026-05-01 comes after 2026-03-01")

    def test_undated_rows_go_last(self):
        undated = "| — | Zeta 📄 | [Zeta Report](https://example.com/zeta.pdf) |"
        self.assertEqual(self.errors(make_readme(general=(A, C, undated))), [])
        self.assertError(make_readme(general=(undated, A, C)), "go at the end of the table")

    def test_month_only_date_is_allowed(self):
        month = "| 2025-12 | Eta 📝 | [Eta Retro](https://example.com/eta) |"
        self.assertEqual(self.errors(make_readme(general=(A, month, C))), [])

    def test_bad_date(self):
        bad = "| 2026-13-01 | Theta | [Theta](https://arxiv.org/abs/2601.00010) |"
        self.assertError(make_readme(general=(A, bad, C)), "date must be")

    def test_wrong_column_count(self):
        bad = "| 2026-04-01 | Iota | [Iota](https://arxiv.org/abs/2604.00011) | extra |"
        self.assertError(make_readme(general=(A, bad, C)), "3 columns")

    def test_report_must_be_a_link(self):
        bad = "| 2026-04-01 | Iota | Iota Report |"
        self.assertError(make_readme(general=(A, bad, C)), "markdown link")

    def test_duplicate_link_across_sections(self):
        dup = "| 2024-02-02 | Alpha KR | [Alpha](https://arxiv.org/abs/2605.00001v2) |"
        self.assertError(make_readme(korean=(dup,)), "duplicate report link")

    def test_duplicate_model_name(self):
        dup = "| 2024-02-02 | Alpha | [Alpha Korean](https://arxiv.org/abs/2402.00099) |"
        self.assertError(make_readme(korean=(dup,)), "duplicate model name")

    def test_non_arxiv_link_needs_pdf_or_blog_tag(self):
        bad = "| 2026-03-01 | Beta | [Beta Report](https://example.com/beta.pdf) |"
        self.assertError(make_readme(general=(A, bad, C)), "need 📄")

    def test_arxiv_link_must_not_have_pdf_tag(self):
        bad = "| 2026-05-01 | Alpha 📄 | [Alpha](https://arxiv.org/abs/2605.00001) |"
        self.assertError(make_readme(general=(bad, B, C)), "must not carry")

    def test_missing_contents_entry(self):
        text = make_readme().replace("  - [🇰🇷 Korean](#-korean) (1)\n", "")
        self.assertError(text, "missing from Contents")


class CheckPrTest(unittest.TestCase):
    base = make_readme()

    def run_check(self, head, pr_body, issue=None):
        return check_pr.check(self.base, head, pr_body, lambda n: issue)

    def test_one_report_with_matching_issue_passes(self):
        head = make_readme(general=(NEW, A, B, C))
        errors, _ = self.run_check(head, "Closes #15",
                                   issue_body("Delta Technical Report", "https://arxiv.org/abs/2606.00005"))
        self.assertEqual(errors, [])

    def test_two_reports_in_one_pr_fail(self):
        head = make_readme(general=(NEW2, NEW, A, B, C))
        errors, _ = self.run_check(head, "Closes #15")
        self.assertEqual(len(errors), 1)
        self.assertIn("adds 2 reports", errors[0])

    def test_pr_without_new_reports_is_skipped(self):
        head = make_readme(general=(A, C, B), badge=4)  # reorder only
        errors, notes = self.run_check(head, "")
        self.assertEqual(errors, [])
        self.assertIn("no report rows", notes[0])

    def test_must_close_exactly_one_issue(self):
        head = make_readme(general=(NEW, A, B, C))
        self.assertIn("found none", self.run_check(head, "Adds Delta")[0][0])
        self.assertIn("#3, #4", self.run_check(head, "Closes #3, closes #4")[0][0])

    def test_commented_template_line_does_not_count(self):
        head = make_readme(general=(NEW, A, B, C))
        self.assertIn("found none", self.run_check(head, "<!-- Closes #N -->\n<!-- Closes #7 -->")[0][0])

    def test_issue_must_use_the_form(self):
        head = make_readme(general=(NEW, A, B, C))
        errors, _ = self.run_check(head, "Closes #15", "please add delta https://arxiv.org/abs/2606.00005")
        self.assertIn("form", errors[0])

    def test_issue_with_two_links_fails(self):
        head = make_readme(general=(NEW, A, B, C))
        body = issue_body("Delta Technical Report",
                          "https://arxiv.org/abs/2606.00005\nhttps://arxiv.org/abs/2606.00006")
        self.assertIn("exactly one source link", self.run_check(head, "Closes #15", body)[0][0])

    def test_issue_link_must_match_row(self):
        head = make_readme(general=(NEW, A, B, C))
        body = issue_body("Delta Technical Report", "https://arxiv.org/abs/2606.00099")
        self.assertIn("but the added row links", self.run_check(head, "Closes #15", body)[0][0])

    def test_issue_link_matches_other_arxiv_spelling(self):
        head = make_readme(general=(NEW, A, B, C))
        body = issue_body("Delta Technical Report", "https://arxiv.org/pdf/2606.00005v2")
        self.assertEqual(self.run_check(head, "Fixes #15", body)[0], [])

    def test_issue_title_must_match_row(self):
        head = make_readme(general=(NEW, A, B, C))
        body = issue_body("Delta Report", "https://arxiv.org/abs/2606.00005")
        self.assertIn("does not match", self.run_check(head, "Closes #15", body)[0][0])


if __name__ == "__main__":
    unittest.main()
