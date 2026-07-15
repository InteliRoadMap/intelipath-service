"""
Overlay FLM curriculum coverage onto the roadmap.sh skill catalog.

roadmap.sh (SkillDataTemplate.csv) stays the source of truth for what a career
requires. This tool only answers, per skill:
  - which FLM course(s) teach it        -> coverage
  - which required skills NO course teaches -> the self-study GAP
  - which concrete skills FLM teaches that aren't in the catalog -> candidates to add

Skills are pulled from each course's CLOs and mapped to the fixed catalog vocabulary
via the shared LLM (app.services.llm_service). With no LLM key it falls back to a
plain keyword match so the pipeline still runs.

Usage (from intelipath-service/):
    python -m app.scrapers.flm.flm_to_coverage \
        --flm flm_se.json \
        --catalog ../intelipath-backend/data/SkillDataTemplate.csv \
        --career Backend \
        --out flm_coverage.json
"""
import argparse
import csv
import json
import logging

from app.services.llm_service import complete_json, is_enabled

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("flm.coverage")

_SYS = (
    "You map university course learning outcomes (CLOs) to a FIXED catalog of "
    "professional IT skills. Given a course's CLOs and the allowed skill list, "
    "return ONLY the catalog skills the course genuinely teaches, using the exact "
    "names from the list. Also list concrete extra technical skills the course "
    "clearly teaches that are NOT in the catalog. Never invent catalog names, and "
    "do not include soft/administrative skills.\n"
    'Respond ONLY as JSON: {"matched": ["Skill A", ...], "extra": ["X", ...]}.'
)


def load_catalog(path: str) -> list[dict]:
    """Read SkillDataTemplate.csv -> [{name, category, careers, importance}]."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    out = []
    for r in rows[1:]:  # skip header
        if len(r) < 3 or not r[2].strip():
            continue
        out.append(
            {
                "name": r[2].strip(),
                "category": r[0].strip() if r else "",
                "careers": [c.strip() for c in (r[1] or "").split(",") if c.strip()],
                "importance": r[3].strip() if len(r) > 3 else "",
            }
        )
    return out


def _match_llm(clo_text: str, catalog_names: list[str]) -> tuple[list[str], list[str]] | None:
    user = "Allowed catalog skills:\n" + ", ".join(catalog_names) + "\n\nCourse CLOs:\n" + clo_text
    res = complete_json(_SYS, user)
    if not res:
        return None
    allowed = {n.lower(): n for n in catalog_names}
    matched = [allowed[s.lower()] for s in (res.get("matched") or []) if isinstance(s, str) and s.lower() in allowed]
    extra = [s.strip() for s in (res.get("extra") or []) if isinstance(s, str) and s.strip()]
    # de-dup preserving order
    matched = list(dict.fromkeys(matched))
    extra = list(dict.fromkeys(extra))
    return matched, extra


def _match_keyword(clo_text: str, catalog_names: list[str]) -> tuple[list[str], list[str]]:
    low = clo_text.lower()
    matched = [n for n in catalog_names if n.lower() in low]
    return matched, []


def _clo_text(subject: dict) -> str:
    clos = [
        c.get("outcome", "")
        for syl in (subject.get("syllabus") or [])
        for c in (syl.get("clos") or [])
    ]
    return "\n".join(f"- {c}" for c in clos if c)


def build_coverage(flm: dict, catalog: list[dict], career: str | None) -> dict:
    names = [c["name"] for c in catalog]
    use_llm = is_enabled()
    log.info("Skill matching: %s", "LLM" if use_llm else "keyword fallback (no LLM key)")

    subject_coverage: list[dict] = []
    covers: dict[str, list[str]] = {}
    extra_all: dict[str, list[str]] = {}
    prerequisites: list[dict] = []

    for s in flm.get("subjects", []):
        code = s.get("code", "")
        clo_text = _clo_text(s)
        if not clo_text:
            matched, extra = [], []
        else:
            matched = extra = None
            if use_llm:
                r = _match_llm(clo_text, names)
                if r is not None:
                    matched, extra = r
            if matched is None:
                matched, extra = _match_keyword(clo_text, names)

        subject_coverage.append({"code": code, "matched": matched, "extra": extra})
        for m in matched:
            covers.setdefault(m, []).append(code)
        for e in extra:
            extra_all.setdefault(e, []).append(code)
        for p in (s.get("prerequisites") or []):
            prerequisites.append(p)

    # Gap = catalog skills (optionally for one career) that no course covers.
    scoped = [c for c in catalog if not career or career in c["careers"]]
    covered = [c["name"] for c in scoped if c["name"] in covers]
    gap = [
        {"name": c["name"], "category": c["category"], "importance": c["importance"]}
        for c in scoped
        if c["name"] not in covers
    ]

    return {
        "career_filter": career or "ALL",
        "summary": {
            "catalog_skills": len(scoped),
            "covered": len(covered),
            "gap": len(gap),
            "extra_not_in_catalog": len(extra_all),
        },
        "skill_coverage": {k: covers[k] for k in covered},
        "gap": gap,
        "extra_skills": extra_all,
        "subject_coverage": subject_coverage,
        "prerequisites": prerequisites,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Map FLM course CLOs onto the roadmap.sh skill catalog")
    ap.add_argument("--flm", default="flm_se.json", help="crawl output from the FLM scraper")
    ap.add_argument("--catalog", required=True, help="path to SkillDataTemplate.csv (roadmap.sh skills)")
    ap.add_argument("--career", help="restrict the gap report to one career (e.g. Backend, Frontend)")
    ap.add_argument("--out", default="flm_coverage.json")
    args = ap.parse_args()

    with open(args.flm, encoding="utf-8") as f:
        flm = json.load(f)
    catalog = load_catalog(args.catalog)
    log.info("Catalog: %d skills | FLM subjects: %d", len(catalog), len(flm.get("subjects", [])))

    result = build_coverage(flm, catalog, args.career)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    su = result["summary"]
    log.info(
        "career=%s catalog=%d covered=%d gap=%d extra=%d -> %s",
        result["career_filter"], su["catalog_skills"], su["covered"], su["gap"],
        su["extra_not_in_catalog"], args.out,
    )


if __name__ == "__main__":
    main()
