"""Parse README.md into report sections and rows. Standard library only."""

import datetime
import re
from collections import OrderedDict

REPORT_HEADER = re.compile(r"^\|\s*Date\s*\|\s*Model\s*\|\s*Report\s*\|\s*$")
HEADING = re.compile(r"^(#{2,3})\s+(.+?)\s*$")
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
BADGE = re.compile(r"img\.shields\.io/badge/reports-(\d+)-")
TOC_ENTRY = re.compile(r"^(\s*)- \[(.+?)\]\(#[^)]*\)(?: \((\d+)\))?\s*$")
DATE = re.compile(r"^\d{4}-\d{2}(?:-\d{2})?$")  # YYYY-MM when the day is unknown
NO_DATE = "—"
TAGS = ("🧩", "🔓", "📄", "📝")


class Row(object):
    def __init__(self, line_no, line, cells, section, subsection):
        self.line_no = line_no
        self.line = line
        self.cells = cells
        self.section = section
        self.subsection = subsection

    @property
    def date(self):
        return self.cells[0] if self.cells else ""

    @property
    def model_cell(self):
        return self.cells[1] if len(self.cells) > 1 else ""

    @property
    def model(self):
        name = self.model_cell
        for tag in TAGS:
            name = name.replace(tag, "")
        return " ".join(name.split())

    @property
    def tags(self):
        return [t for t in TAGS if t in self.model_cell]

    @property
    def link(self):
        if len(self.cells) < 3:
            return None
        m = LINK.search(self.cells[2])
        return (m.group(1), m.group(2)) if m else None

    @property
    def title(self):
        link = self.link
        return link[0] if link else None

    @property
    def url(self):
        link = self.link
        return link[1] if link else None


def split_cells(line):
    inner = line.strip()
    if inner.startswith("|"):
        inner = inner[1:]
    if inner.endswith("|"):
        inner = inner[:-1]
    return [c.strip() for c in inner.split("|")]


def normalize_url(url):
    """Make different spellings of the same report compare equal."""
    u = url.strip().rstrip("/")
    u = re.sub(r"^http://", "https://", u)
    u = u.replace("://www.", "://")
    m = re.match(r"https://arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?$", u)
    if m:
        return "arxiv:" + m.group(1)
    return u.lower()


def is_arxiv(url):
    return normalize_url(url).startswith("arxiv:")


class Readme(object):
    def __init__(self, text):
        self.text = text
        self.lines = text.splitlines()
        self.badge = None
        self.toc = OrderedDict()  # title -> count or None
        self.rows = []
        # heading title -> level, in document order, only headings that hold report rows
        self.report_headings = OrderedDict()
        self.children = OrderedDict()  # level-2 title -> [level-3 titles]
        self.headings = OrderedDict()  # every heading title -> level
        self._parse()

    def _parse(self):
        m = BADGE.search(self.text)
        self.badge = int(m.group(1)) if m else None

        section = subsection = None
        in_code = in_report_table = in_toc = False
        for i, line in enumerate(self.lines, 1):
            if line.lstrip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            h = HEADING.match(line)
            if h:
                level, title = len(h.group(1)), h.group(2)
                self.headings[title] = level
                in_report_table = False
                in_toc = level == 2 and title == "Contents"
                if level == 2:
                    section, subsection = title, None
                    self.children.setdefault(title, [])
                else:
                    subsection = title
                    if section is not None:
                        self.children.setdefault(section, []).append(title)
                continue
            if in_toc:
                t = TOC_ENTRY.match(line)
                if t:
                    self.toc[t.group(2)] = int(t.group(3)) if t.group(3) else None
                continue
            if REPORT_HEADER.match(line):
                in_report_table = True
                continue
            if not line.startswith("|"):
                in_report_table = False
                continue
            if not in_report_table or re.match(r"^\|\s*-{3}", line):
                continue
            row = Row(i, line, split_cells(line), section, subsection)
            self.rows.append(row)
            if section is not None:
                self.report_headings.setdefault(section, 2)
            if subsection is not None:
                self.report_headings.setdefault(subsection, 3)

    def count(self, title):
        level = self.headings.get(title)
        if level == 2:
            return sum(1 for r in self.rows if r.section == title)
        return sum(1 for r in self.rows if r.subsection == title)

    def urls(self):
        return {normalize_url(r.url): r for r in self.rows if r.url}


def valid_date(text):
    if not DATE.match(text):
        return False
    try:
        datetime.date.fromisoformat(text if len(text) == 10 else text + "-01")
    except ValueError:
        return False
    return True
