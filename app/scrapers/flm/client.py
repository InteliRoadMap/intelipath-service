"""
Low-level HTTP client for FLM (FPT Learning Management, flm.fpt.edu.vn).

FLM is an ASP.NET WebForms app: every search is a form POST that must echo back
the per-page hidden tokens (__VIEWSTATE / __VIEWSTATEGENERATOR / __EVENTVALIDATION).
So a "search" is really: GET the page, scrape those tokens, then POST them plus the
search field. Plain POSTs without the tokens are rejected.

Auth is a browser session cookie (login via FEID first). Put the full `Cookie:`
header from a logged-in request into .env as FLM_COOKIE, or pass cookie=... here.
"""
import logging
import time
from typing import Optional

import requests
from bs4 import BeautifulSoup

from app.config.config import settings

logger = logging.getLogger(__name__)

# ASP.NET WebForms hidden fields to post back on every form submit (from the HAR).
_HIDDEN_FIELDS = (
    "__EVENTTARGET",
    "__EVENTARGUMENT",
    "__VIEWSTATE",
    "__VIEWSTATEGENERATOR",
    "__VIEWSTATEENCRYPTED",
    "__EVENTVALIDATION",
)

# MUST match the browser that obtained cf_clearance — Cloudflare binds the
# clearance cookie to (IP, User-Agent). Override via FlmClient(user_agent=...) or
# the FLM_USER_AGENT env var if your Chrome version differs.
_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36"
)


class FlmAuthError(RuntimeError):
    """FLM redirected to login — the session cookie is missing or expired."""


class FlmClient:
    """A thin, polite, session-based client for FLM's WebForms pages."""

    # WebForms control-id prefix observed in the HAR (ctl00$ContentPlaceHolder1$...).
    CP = "ctl00$ContentPlaceHolder1$"

    def __init__(
        self,
        cookie: Optional[str] = None,
        base_url: Optional[str] = None,
        delay_ms: Optional[int] = None,
        user_agent: Optional[str] = None,
    ):
        self.base_url = (base_url or settings.flm_base_url).rstrip("/")
        self.delay = (delay_ms if delay_ms is not None else settings.flm_delay_ms) / 1000.0
        self.session = requests.Session()
        ua = user_agent or getattr(settings, "flm_user_agent", "") or _UA
        self.session.headers.update(
            {
                "User-Agent": ua,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            }
        )
        cookie = cookie or settings.flm_cookie
        if cookie:
            self.session.headers["Cookie"] = cookie.strip()

    # -- internals ----------------------------------------------------------

    def _url(self, path: str) -> str:
        return path if path.startswith("http") else f"{self.base_url}/{path.lstrip('/')}"

    def _check_auth(self, resp: requests.Response) -> None:
        final = resp.url.lower()
        if (
            "loginwithfeid" in final
            or "feid.fpt.edu.vn" in final
            or "/home/login" in final
            or "accounts.google.com" in final
        ):
            raise FlmAuthError(
                "FLM redirected to login — set a valid FLM_COOKIE (session expired?)."
            )

    def get_soup(self, path: str, params: Optional[dict] = None) -> BeautifulSoup:
        time.sleep(self.delay)
        resp = self.session.get(self._url(path), params=params, timeout=30)
        self._check_auth(resp)
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "html.parser")

    def get_json(self, path: str, params: Optional[dict] = None):
        time.sleep(self.delay)
        resp = self.session.get(
            self._url(path),
            params=params,
            timeout=30,
            headers={
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "X-Requested-With": "XMLHttpRequest",
            },
        )
        self._check_auth(resp)
        resp.raise_for_status()
        return resp.json()

    @staticmethod
    def _hidden_fields(soup: BeautifulSoup) -> dict:
        data = {}
        for name in _HIDDEN_FIELDS:
            el = soup.find("input", {"name": name})
            if el is not None:
                data[name] = el.get("value", "")
        return data

    def search(self, path: str, fields: dict) -> BeautifulSoup:
        """WebForms postback: GET the page for its hidden tokens, then POST the search."""
        page = self.get_soup(path)
        data = self._hidden_fields(page)
        if "__VIEWSTATE" not in data:
            raise FlmAuthError(
                f"No __VIEWSTATE on {path} — likely not logged in or page moved."
            )
        data.update(fields)
        time.sleep(self.delay)
        resp = self.session.post(self._url(path), data=data, timeout=30)
        self._check_auth(resp)
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "html.parser")

    # -- endpoint wrappers (paths + field names taken from the HAR) ----------

    def subject_codes(self, term: str) -> list[str]:
        """Autocomplete handler → subject codes starting with `term`."""
        data = self.get_json("/api/ListSubjectCodeHandler.ashx", {"term": term})
        out = []
        for it in data if isinstance(data, list) else []:
            if isinstance(it, str):
                out.append(it)
            elif isinstance(it, dict):
                out.append(it.get("value") or it.get("label") or "")
        return [c for c in out if c]

    def search_syllabus(self, subject_code: str) -> BeautifulSoup:
        return self.search(
            "/gui/role/student/SyllabusManagement",
            {
                self.CP + "ddlSeachOn": "Code",
                self.CP + "txtSubCode": subject_code,
                self.CP + "btnSearch": "Search",
            },
        )

    def syllabus_details(self, syl_id) -> BeautifulSoup:
        return self.get_soup("/gui/role/student/SyllabusDetails", {"sylID": syl_id})

    def search_curriculum(self, keyword: str) -> BeautifulSoup:
        return self.search(
            "/gui/role/student/ListCurriculum",
            {
                self.CP + "ddlSeachOn": "Code",
                self.CP + "txtKeyword": keyword,
                self.CP + "btnSearch": "Search",
            },
        )

    def curriculum_details(self, cur_id) -> BeautifulSoup:
        return self.get_soup("/gui/role/student/CurriculumDetails", {"curid": cur_id})

    def search_prerequisites(self, subject_code: str) -> BeautifulSoup:
        return self.search(
            "/gui/tool/AllPrequisiteSubject",
            {
                self.CP + "txtSubCode": subject_code,
                self.CP + "btnSearch": "Search",
            },
        )
