import subprocess
import time
import random
import logging
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class CurlEngine:
    """
    Uses the system `curl` command via subprocess, matching the original Java CurlEngine.
    This avoids Python's TLS fingerprint which CloudFlare easily detects and blocks.
    """

    @staticmethod
    def get_document(url: str, retries: int = 3) -> BeautifulSoup | None:
        if not url or not url.strip():
            return None

        for attempt in range(retries):
            try:
                # Randomized delay to simulate human timing (same as Java version)
                time.sleep(1.0 + random.random() * 2.0)

                import os
                curl_cmd = "curl.exe" if os.name == "nt" else "curl"
                
                command = [
                    curl_cmd,
                    "-s",  # silent
                    "-H", "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                    "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
                    "-H", "Accept-Language: en-US,en;q=0.5",
                    "--compressed",
                    url
                ]

                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=30
                )

                if result.returncode != 0:
                    logger.error(f"Curl exited with code {result.returncode} for {url}")
                    if attempt < retries - 1:
                        time.sleep(2)
                    continue

                page_source = result.stdout

                # Check for CloudFlare blocks (same as Java version)
                if ("Access denied" in page_source and "Cloudflare" in page_source) or "Just a moment..." in page_source:
                    logger.warning(f"Blocked by Cloudflare for URL: {url}")
                    raise BlockedIpException(f"Blocked by Cloudflare for URL: {url}")

                return BeautifulSoup(page_source, "html.parser")

            except BlockedIpException:
                raise  # Bubble up CloudFlare blocks immediately
            except Exception as e:
                if attempt == retries - 1:
                    logger.error(f"Failed to connect after {retries} retries: {url} - {e}")
                else:
                    logger.warning(f"Error '{e}' on attempt {attempt + 1} for {url}. Retrying in 2s...")
                    time.sleep(2)

        return None


class BlockedIpException(Exception):
    """Raised when CloudFlare blocks the request."""
    pass
