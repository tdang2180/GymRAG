import re
from dataclasses import dataclass

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

# Page chrome and interactive widgets that never hold answers.
DROP_TAGS = [
    "script", "style", "noscript", "svg", "img", "iframe",
    "button", "input", "select", "textarea", "nav", "footer", "aside",
]
BLOCK_TAGS = {
    "p", "div", "li", "ul", "ol", "dl", "dt", "dd", "section", "article",
    "main", "blockquote", "form", "pre",
}
# Class names such as "h4" (a styled div) or "suspend-head" mark a heading.
HEADING_CLASS = re.compile(r"^h([1-6])$")
HEAD_SUFFIX = "-head"
HEAD_SUFFIX_LEVEL = 2
SENTENCE_END = (".", "!", "?", ":", ";", '"', "”", "’", ")")
MIN_SENTENCE_WORDS = 3
MIN_UNPUNCTUATED_WORDS = 12
MIN_REPEAT_WORDS = 8


@dataclass(frozen=True)
class Section:
    heading: str
    paragraphs: list[str]


def _clean(text: str):
    return " ".join(text.split())


def _is_prose(paragraph: str):
    """Keep sentences, drop labels, menu items and button text ("Find Club", "Please wait ...")."""
    words = len(paragraph.split())
    if paragraph.endswith("..."):
        return False
    if paragraph.endswith(SENTENCE_END):
        return words >= MIN_SENTENCE_WORDS
    return words >= MIN_UNPUNCTUATED_WORDS


def _drop_repeats(paragraphs: list[str]):
    """Drop exact repeats and long paragraphs that sit inside another one.

    Some pages show a shortened blurb next to a hidden full description.
    """
    kept = []
    for index, paragraph in enumerate(paragraphs):
        if paragraph in paragraphs[:index]:
            continue
        inside_another = len(paragraph.split()) >= MIN_REPEAT_WORDS and any(
            paragraph != other and paragraph in other for other in paragraphs
        )
        if not inside_another:
            kept.append(paragraph)
    return kept


def _heading_level(tag: Tag):
    if re.fullmatch(r"h[1-6]", tag.name):
        return int(tag.name[1])
    for name in tag.get("class", []):
        match = HEADING_CLASS.match(name)
        if match:
            return int(match.group(1))
        if name.endswith(HEAD_SUFFIX):
            return HEAD_SUFFIX_LEVEL
    return None


def _table_lines(table: Tag):
    """One line per row so each row stands alone.

    - Header table (a <th> row, or 3+ columns): "Header: value; Header: value".
    - Label table (two columns, no header): "Label: value".
    - One-row or one-column tables are page layout, so only prose lines are kept.
    """
    rows = []
    has_header_row = False
    for tr in table.find_all("tr"):
        cells = [_clean(cell.get_text(" ")) for cell in tr.find_all(["th", "td"])]
        if any(cells):
            has_header_row = has_header_row or (not rows and tr.find("th") is not None)
            rows.append(cells)
    width = max((len(row) for row in rows), default=0)

    def note(row):  # a row spanning the table, such as a footnote
        return [" ".join(row)] if _is_prose(" ".join(row)) else []

    if width < 2 or len(rows) < 2:
        return [line for row in rows for line in note([c for c in row if c])]
    lines = []
    if has_header_row or width > 2:
        header, *body = rows
    else:
        header, body = None, rows
    for row in body:
        if len(row) < 2:
            lines.extend(note(row))
        elif header is None:
            lines.append(f"{row[0].rstrip(':')}: {row[1]}")
        else:
            lines.append("; ".join(f"{h}: {v}" for h, v in zip(header, row) if h and v))
    return lines


class _Collector:
    def __init__(self, default_heading: str):
        self.sections = []
        self._default_heading = default_heading
        self._path = []  # (level, title) of the headings above the current text
        self._paragraphs = []
        self._inline = []

    def text(self, value: str):
        self._inline.append(value)

    def end_paragraph(self):
        paragraph = _clean("".join(self._inline))
        self._inline = []
        if _is_prose(paragraph):
            self._paragraphs.append(paragraph)

    def add_lines(self, lines: list[str]):
        self.end_paragraph()
        self._paragraphs.extend(line for line in lines if line)

    def start_heading(self, level: int, title: str):
        self.end_paragraph()
        self._flush()
        while self._path and self._path[-1][0] >= level:
            self._path.pop()
        self._path.append((level, title))

    def finish(self):
        self.end_paragraph()
        self._flush()

    def _flush(self):
        if not self._paragraphs:
            return
        titles = [title for _, title in self._path] or [self._default_heading]
        paragraphs = _drop_repeats(self._paragraphs)
        self.sections.append(Section(" > ".join(titles), paragraphs))
        self._paragraphs = []


def _walk(node: Tag, out: _Collector):
    for child in node.children:
        if isinstance(child, Comment):
            continue
        if isinstance(child, NavigableString):
            out.text(str(child))
            continue
        level = _heading_level(child)
        if level is not None:
            title = _clean(child.get_text(" "))
            if title:
                out.start_heading(level, title)
        elif child.name == "table":
            out.add_lines(_table_lines(child))
        elif child.name == "br":
            out.text(" ")
        elif child.name in BLOCK_TAGS:
            out.end_paragraph()
            _walk(child, out)
            out.end_paragraph()
        else:
            _walk(child, out)


def parse_sections(html: str, default_heading: str):
    """Split a page's main content into sections, in document order.

    Hidden elements are kept on purpose: some pages put answers in modal
    markup that is only hidden by CSS.
    """
    soup = BeautifulSoup(html, "html.parser")
    root = soup.find(attrs={"role": "main"}) or soup.find("main")
    if root is None:
        # Falling back to the whole body would pull in the site header and footer.
        raise ValueError("page has no main content region")
    for tag in root(DROP_TAGS):
        tag.decompose()
    for link in root.find_all("a", href=re.compile(r"^(javascript:|#$)")):
        link.decompose()  # "More Information" style controls, not content
    out = _Collector(default_heading)
    _walk(root, out)
    out.finish()
    return out.sections
