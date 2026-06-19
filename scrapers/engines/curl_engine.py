import requests
from bs4 import BeautifulSoup
import time
import logging

logger = logging.getLogger(__name__)

class CurlEngine:
    @staticmethod
    def get_document(url: str, retries=3) -> BeautifulSoup | None:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        }
        for attempt in range(retries):
            try:
                response = requests.get(url, headers=headers, timeout=10)
                if response.status_code == 200:
                    return BeautifulSoup(response.text, "html.parser")
                elif response.status_code in [403, 429]:
                    logger.warning(f"Blocked or Rate Limited {response.status_code} for {url}. Sleeping...")
                    time.sleep(2 ** attempt * 2)
                else:
                    logger.error(f"Failed to fetch {url} with status {response.status_code}")
            except Exception as e:
                logger.error(f"Exception fetching {url}: {e}")
                time.sleep(2 ** attempt)
        return None
