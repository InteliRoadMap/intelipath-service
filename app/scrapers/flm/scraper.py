"""
FLM scraper — pulls the data that anchors IntelIPath's roadmap to a real FPT
curriculum: subjects, syllabus CLOs (= skills), and prerequisites (= roadmap edges).

Setup:
    1. Log in to flm.fpt.edu.vn (via FEID) in a browser.
    2. DevTools -> Network -> click any flm request -> copy the whole `Cookie:` header.
    3. Put it in intelipath-service/.env as:  FLM_COOKIE=<that cookie string>

Usage (run from the intelipath-service/ directory):
    python -m app.scrapers.flm.scraper codes      --term SE
    python -m app.scrapers.flm.scraper syllabus   --code SWE201c
    python -m app.scrapers.flm.scraper curriculum --curid 2507
    python -m app.scrapers.flm.scraper prereq     --code SWE201c
    python -m app.scrapers.flm.scraper crawl      --prefixes SE,SWE,PRN,DBI --out flm_data.json

Add `--dump ./debug` to any command to save the raw HTML for selector tuning.
"""
import argparse
import json
import logging
import pathlib
import sys

from app.scrapers.flm import parsers as P
from app.scrapers.flm.client import FlmAuthError, FlmClient

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("flm")

_DUMP_DIR = None


def _dump(name: str, soup) -> None:
    if _DUMP_DIR:
        d = pathlib.Path(_DUMP_DIR)
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{name}.html").write_text(str(soup), encoding="utf-8")


def _print(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def scrape_syllabus(client: FlmClient, code: str) -> list[dict]:
    """Search a subject code, then pull each matching syllabus (meta + CLOs)."""
    results = client.search_syllabus(code)
    _dump(f"syl_search_{code}", results)
    out = []
    for link in P.find_syllabus_links(results):
        page = client.syllabus_details(link["sylID"])
        _dump(f"syl_{link['sylID']}", page)
        out.append(
            {
                "sylID": link["sylID"],
                "meta": P.parse_syllabus_meta(page),
                "clos": P.parse_clos(page),
            }
        )
    return out


def cmd_codes(client: FlmClient, args) -> None:
    codes: list[str] = []
    for term in args.term.split(","):
        codes += client.subject_codes(term.strip())
    _print(sorted(set(codes)))


def cmd_syllabus(client: FlmClient, args) -> None:
    _print({"code": args.code, "syllabus": scrape_syllabus(client, args.code)})


def cmd_curricula(client: FlmClient, args) -> None:
    """Search curricula by keyword -> list of {curid, text} so you can find one."""
    results = client.search_curriculum(args.keyword)
    _dump(f"cur_search_{args.keyword}", results)
    _print({"keyword": args.keyword, "curricula": P.find_curriculum_links(results)})


def cmd_curriculum(client: FlmClient, args) -> None:
    page = client.curriculum_details(args.curid)
    _dump(f"cur_{args.curid}", page)
    _print({"curid": args.curid, "subjects": P.parse_curriculum_subjects(page)})


def cmd_prereq(client: FlmClient, args) -> None:
    results = client.search_prerequisites(args.code)
    _dump(f"prereq_{args.code}", results)
    _print({"code": args.code, "prerequisites": P.parse_prerequisites(results)})


def cmd_crawl(client: FlmClient, args) -> None:
    if args.codes:
        codes = sorted({c.strip() for c in args.codes.split(",") if c.strip()})
        log.info("Crawling %d explicit subject codes", len(codes))
    elif args.prefixes:
        prefixes = [p.strip() for p in args.prefixes.split(",") if p.strip()]
        codes = sorted({c for p in prefixes for c in client.subject_codes(p)})
        log.info("Discovered %d subject codes from prefixes %s", len(codes), prefixes)
    else:
        log.error("Pass --codes or --prefixes")
        return

    data = {"subjects": []}
    for code in codes:
        try:
            entry = {
                "code": code,
                "syllabus": scrape_syllabus(client, code),
                "prerequisites": P.parse_prerequisites(client.search_prerequisites(code)),
            }
            data["subjects"].append(entry)
            log.info(
                "  %-12s %d syllabus, %d prereq rows",
                code,
                len(entry["syllabus"]),
                len(entry["prerequisites"]),
            )
        except FlmAuthError:
            raise
        except Exception as exc:  # noqa: BLE001 - keep crawling other subjects
            log.warning("  %-12s failed: %s", code, exc)

    out = pathlib.Path(args.out)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("Wrote %s (%d subjects)", out, len(data["subjects"]))


def main() -> None:
    global _DUMP_DIR
    # Shared flags, accepted AFTER the subcommand (e.g. `syllabus --code X --dump d`).
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--cookie", help="override FLM_COOKIE from .env")
    common.add_argument("--dump", help="directory to save raw HTML for selector tuning")

    ap = argparse.ArgumentParser(description="FLM (FPT Learning Management) scraper")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("codes", parents=[common], help="list subject codes for a search term")
    p.add_argument("--term", required=True, help="prefix(es), comma-separated (e.g. SE,SWE)")
    p = sub.add_parser("syllabus", parents=[common], help="syllabus meta + CLOs for a subject code")
    p.add_argument("--code", required=True)
    p = sub.add_parser("curricula", parents=[common], help="search curricula by keyword -> curid")
    p.add_argument("--keyword", required=True, help="curriculum code/name (e.g. SE, BIT_SE)")
    p = sub.add_parser("curriculum", parents=[common], help="subjects in a curriculum by curid")
    p.add_argument("--curid", required=True)
    p = sub.add_parser("prereq", parents=[common], help="prerequisites for a subject code")
    p.add_argument("--code", required=True)
    p = sub.add_parser("crawl", parents=[common], help="crawl syllabi + prerequisites for many subjects")
    p.add_argument("--codes", help="explicit subject codes, comma-separated (e.g. PRO192,CSD201,PRJ301)")
    p.add_argument("--prefixes", help="OR discover by prefix via autocomplete (e.g. SWE,PRO,PRJ)")
    p.add_argument("--out", default="flm_data.json")

    args = ap.parse_args()
    _DUMP_DIR = args.dump
    client = FlmClient(cookie=args.cookie)

    handlers = {
        "codes": cmd_codes,
        "syllabus": cmd_syllabus,
        "curriculum": cmd_curriculum,
        "prereq": cmd_prereq,
        "crawl": cmd_crawl,
    }
    try:
        handlers[args.cmd](client, args)
    except FlmAuthError as exc:
        log.error("AUTH: %s", exc)
        sys.exit(2)


if __name__ == "__main__":
    main()
