"""
Parse FLM HTML pages into structured records.

The reference HAR stripped response bodies, so the exact markup isn't known here.
These parsers are therefore written defensively: they key off stable signals — the
`sylID` / `curid` links and header-text matching — and fall back to generic table
extraction. Run the scraper with `--dump <dir>` to save raw HTML, then tighten the
selectors below against a real page.
"""
import re
from bs4 import BeautifulSoup, Tag

_SYL_RE = re.compile(r"SyllabusDetails(?:\.aspx)?\?sylID=(\d+)", re.I)
_CUR_RE = re.compile(r"CurriculumDetails(?:\.aspx)?\?curid=(\d+)", re.I)
_COMBO_RE = re.compile(r"/Compo/Detail/(\d+)", re.I)
_ELECTIVE_RE = re.compile(r"/Elective/Detail/(\d+)", re.I)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def table_records(table: Tag) -> list[dict]:
    """Turn one <table> into a list of {header: cell} dicts (+ *_href for links)."""
    rows = table.find_all("tr")
    if not rows:
        return []
    header_cells = rows[0].find_all(["th", "td"])
    headers = [_clean(c.get_text()) or f"col{i}" for i, c in enumerate(header_cells)]
    out = []
    for r in rows[1:]:
        cells = r.find_all(["td", "th"])
        if not cells:
            continue
        rec = {}
        for i, c in enumerate(cells):
            key = headers[i] if i < len(headers) else f"col{i}"
            rec[key] = _clean(c.get_text())
            link = c.find("a", href=True)
            if link:
                rec[key + "_href"] = link["href"]
        out.append(rec)
    return out


def all_tables(soup: BeautifulSoup) -> list[list[dict]]:
    return [recs for t in soup.find_all("table") if (recs := table_records(t))]


def find_syllabus_links(soup: BeautifulSoup) -> list[dict]:
    """Discover sylID links on a syllabus search-results page."""
    seen = {}
    for a in soup.find_all("a", href=_SYL_RE):
        sid = _SYL_RE.search(a["href"]).group(1)
        seen.setdefault(sid, {"sylID": sid, "text": _clean(a.get_text())})
    return list(seen.values())


def find_curriculum_links(soup: BeautifulSoup) -> list[dict]:
    seen = {}
    for a in soup.find_all("a", href=_CUR_RE):
        cid = _CUR_RE.search(a["href"]).group(1)
        seen.setdefault(cid, {"curid": cid, "text": _clean(a.get_text())})
    return list(seen.values())


def _content(soup: BeautifulSoup) -> Tag:
    """The main content region, so link scans skip the (id-heavy) sidebar nav."""
    return soup.find(id="content") or soup


def _detail_ids(soup: BeautifulSoup, pattern: re.Pattern) -> list[str]:
    seen: list[str] = []
    for a in _content(soup).find_all("a", href=True):
        m = pattern.search(a["href"])
        if m and m.group(1) not in seen:
            seen.append(m.group(1))
    return seen


def find_combo_links(soup: BeautifulSoup) -> list[str]:
    """Combo ids from a Compo/ViewComBo list page -> /Compo/Detail/{id}."""
    return _detail_ids(soup, _COMBO_RE)


def find_elective_links(soup: BeautifulSoup) -> list[str]:
    """Elective-group ids from an Elective/ViewElective list page -> /Elective/Detail/{id}."""
    return _detail_ids(soup, _ELECTIVE_RE)


def parse_group_subjects(soup: BeautifulSoup) -> list[dict]:
    """Subjects listed on a Compo/Detail or Elective/Detail page.

    Both render a `table-infomation` table with a `Subject Code` column (combos also
    carry `Semester`; electives don't). Returns [{code, name, semester, note}].
    """
    def _int(v: str):
        v = (v or "").strip()
        return int(v) if v.isdigit() else None

    for t in soup.find_all("table"):
        recs = table_records(t)
        if not recs:
            continue
        keys = " ".join(recs[0].keys()).lower()
        if "subject code" not in keys:
            continue
        out = []
        for r in recs:
            code = (r.get("Subject Code") or "").strip().upper()
            if not code:
                continue
            out.append(
                {
                    "code": code,
                    "name": (r.get("Subject Name") or "").strip(),
                    "semester": _int(r.get("Semester", "")),
                    "note": (r.get("Note") or "").strip(),
                }
            )
        if out:
            return out
    return []


def _pick_table(soup: BeautifulSoup, keywords: tuple[str, ...]) -> list[dict]:
    """Pick the table whose columns best match `keywords`, biggest wins ties."""
    tables = all_tables(soup)
    if not tables:
        return []

    def score(recs: list[dict]) -> int:
        keys = " ".join(recs[0].keys()).lower()
        return sum(k in keys for k in keywords) * 1000 + len(recs)

    return max(tables, key=score)


def parse_curriculum_subjects(soup: BeautifulSoup) -> list[dict]:
    """Subjects on a CurriculumDetails page (code, name, credits, semester...)."""
    return _pick_table(soup, ("code", "subject", "name", "credit", "semester"))


_CLO_CODE = re.compile(r"CLO\s*\d+", re.I)


def parse_clos(soup: BeautifulSoup) -> list[dict]:
    """
    Course Learning Outcomes from a SyllabusDetails page — the skill signal.

    Normalised to [{"code": "CLO1", "outcome": "<learning outcome text>"}]. FLM's
    CLO table columns vary in label ("CLO Details" / "LO Details" / ...), so we
    detect the column holding CLO codes and pair it with the longest-text column.
    """
    for t in soup.find_all("table"):
        recs = table_records(t)
        if not recs:
            continue
        cols = [c for c in recs[0].keys() if not c.endswith("_href")]
        # the code column has cells like "CLO1"
        code_col = next(
            (c for c in cols if any(_CLO_CODE.fullmatch(r.get(c, "")) for r in recs)),
            None,
        )
        if code_col is None:
            continue
        # the outcome column is the wordiest non-code column
        text_cols = [c for c in cols if c != code_col]
        outcome_col = max(
            text_cols,
            key=lambda c: sum(len(r.get(c, "")) for r in recs),
            default=None,
        )
        out = []
        for r in recs:
            code = re.sub(r"\s+", "", r.get(code_col, "")).upper()
            if _CLO_CODE.fullmatch(code):
                out.append({"code": code, "outcome": r.get(outcome_col, "") if outcome_col else ""})
        if out:
            return out
    return []


_META_LABELS = re.compile(
    r"(Subject Code|Subject Name|English Name|No\.? of credits?|Credits?|"
    r"Degree Level|Time Allocation|Pre-?requisite|Description)\s*[:：]?$",
    re.I,
)


def parse_syllabus_meta(soup: BeautifulSoup) -> dict:
    """Labelled header fields (Subject Code / Name / Credits / ...) on a syllabus page."""
    meta = {}
    for lbl in soup.find_all(["td", "span", "label", "th"]):
        m = _META_LABELS.match(_clean(lbl.get_text()))
        if not m:
            continue
        nxt = lbl.find_next(["td", "span"])
        if nxt:
            meta[m.group(1).strip()] = _clean(nxt.get_text())
    return meta


_HTTP_RE = re.compile(r"https?://[^\s'\"<>]+", re.I)


def _first_url_in_row(r: dict, prefer: tuple[str, ...] = ()) -> str:
    """Lift the first URL in a record: prefer named columns, then any link, then any
    http-looking cell text. FLM stores online-material links (Coursera, YouTube, …)
    in the *Note* column, not as a proper <a>, so a text scan is required."""
    for col in prefer:
        href = r.get(col + "_href", "").strip()
        if href:
            return href
        m = _HTTP_RE.search(r.get(col, ""))
        if m:
            return m.group(0)
    for k, v in r.items():
        if k.endswith("_href") and v.strip():
            return v.strip()
    for k, v in r.items():
        if k.endswith("_href"):
            continue
        m = _HTTP_RE.search(v or "")
        if m:
            return m.group(0)
    return ""


def parse_materials(soup: BeautifulSoup) -> list[dict]:
    """
    Learning materials (textbooks / online references) from a SyllabusDetails page.

    The materials table is identified by its columns (MaterialDescription + Author).
    Online materials (Coursera specializations, YouTube, …) carry their link in the
    *Note* column as plain text, so we scan the whole row for a URL and expose it as
    `url` for the frontend to open directly.
    """
    for t in soup.find_all("table"):
        recs = table_records(t)
        if not recs:
            continue
        keys = " ".join(recs[0].keys()).lower()
        if "material" not in keys or "author" not in keys:
            continue
        out = []
        for r in recs:
            desc = r.get("MaterialDescription", "").strip()
            url = _first_url_in_row(r, prefer=("MaterialDescription", "Note"))
            if not (desc or url):
                continue
            online = (
                bool(url)
                or r.get("IsOnline", "").strip().lower() in ("true", "1", "yes", "x")
            )
            out.append(
                {
                    "description": desc,
                    "author": r.get("Author", ""),
                    "publisher": r.get("Publisher", ""),
                    "isbn": r.get("ISBN", ""),
                    "url": url,
                    "note": r.get("Note", ""),
                    "online": online,
                    "main": r.get("IsMainMaterial", "").strip().lower() in ("true", "1", "yes", "x"),
                }
            )
        return out
    return []


def parse_sessions(soup: BeautifulSoup) -> list[dict]:
    """
    Session-by-session schedule from a SyllabusDetails page — the concrete lessons.

    Identified by a table that has both a Session and a Topic column. Each row keeps
    the topic, the LO it maps to, student materials and any download link.
    """
    for t in soup.find_all("table"):
        recs = table_records(t)
        if not recs:
            continue
        keys = [k.lower() for k in recs[0].keys()]
        if not (any(k == "session" for k in keys) and any("topic" in k for k in keys)):
            continue
        out = []
        for r in recs:
            download = r.get("S-Download_href", "").strip()
            if not (download and download.lower().startswith("http")):
                download = _HTTP_RE.search(r.get("S-Download", "") or "")
                download = download.group(0) if download else ""
            out.append(
                {
                    "session": r.get("Session", ""),
                    "topic": r.get("Topic", ""),
                    "lo": r.get("LO", ""),
                    "materials": r.get("Student Materials", ""),
                    "download": download,
                    "url": _first_url_in_row(r, prefer=("URLs", "URL")),
                    "tasks": r.get("Student's Tasks", ""),
                }
            )
        return out
    return []


def parse_prerequisites(soup: BeautifulSoup) -> list[dict]:
    """
    Prerequisite rows from AllPrequisiteSubject — roadmap edges.
    The data table has a 'All subjects need to learn before' column holding the
    (transitive) prerequisite chain; key off that so we don't grab the search form.
    """
    return _pick_table(soup, ("learn before", "syllabus id", "syllabus name", "prerequisite"))
