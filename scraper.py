"""
scraper.py

Handles scraping the Opinion section from El País.
Extracts article titles, URLs and images.
"""

import re
import logging
import requests
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
)

log = logging.getLogger(__name__)

IMAGES_DIR = Path(__file__).parent / "images"
IMAGES_DIR.mkdir(exist_ok=True)


# ─────────────────────────────────────────────────────────────
# Data model
# ─────────────────────────────────────────────────────────────

@dataclass
class Article:
    index: int
    title_es: str = ""
    content_es: str = ""
    image_url: Optional[str] = None
    image_path: Optional[str] = None
    article_url: Optional[str] = None
    title_en: str = ""


# ─────────────────────────────────────────────────────────────
# Scraper
# ─────────────────────────────────────────────────────────────

class ElPaisScraper:
    """
    Scrapes articles from the Opinion section.
    Uses explicit waits and avoids unnecessary page navigation.
    """

    OPINION_URL = "https://elpais.com/opinion/"

    def __init__(self, driver: WebDriver, timeout: int = 8):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)
        self.driver.set_page_load_timeout(20)

    # Public method

    def scrape_opinion_articles(self, max_articles: int = 5) -> list[Article]:
        log.info("Starting scrape of El País Opinion section")

        self._load_opinion_page()
        self._dismiss_consent()

        articles = self._extract_articles(max_articles)

        log.info(f"Scraping finished — {len(articles)} articles collected")
        return articles

    # Page navigation

    def _load_opinion_page(self):
        log.info(f"Loading {self.OPINION_URL}")
        self.driver.get(self.OPINION_URL)

        # Wait until at least one article appears
        self.wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "article"))
        )

    def _dismiss_consent(self):
        # Cookie banner sometimes blocks interaction
        try:
            btn = WebDriverWait(self.driver, 3).until(
                EC.element_to_be_clickable((By.ID, "didomi-notice-agree-button"))
            )
            btn.click()
            log.info("Cookie banner dismissed")
        except TimeoutException:
            pass

    # Extraction logic

    def _extract_articles(self, max_articles: int) -> list[Article]:
        article_elements = self.driver.find_elements(By.CSS_SELECTOR, "article")

        if not article_elements:
            log.error("No article elements found on page")
            return []

        results = []

        for idx, el in enumerate(article_elements[:max_articles], start=1):
            title = self._get_title(el)
            if not title:
                continue

            article = Article(index=idx)
            article.title_es = title
            article.article_url = self._get_article_url(el)
            article.image_url = self._get_image_url(el)

            if article.image_url:
                article.image_path = self._download_image(
                    article.image_url,
                    f"article_{idx}_{self._slugify(title[:40])}"
                )

            results.append(article)
            log.info(f"[{idx}/{max_articles}] {title[:60]}")

        return results

    # Field helpers

    def _get_title(self, el) -> str:
        try:
            node = el.find_element(By.CSS_SELECTOR, "h2 a, h3 a")
            return node.text.strip()
        except NoSuchElementException:
            return ""

    def _get_article_url(self, el) -> str:
        try:
            node = el.find_element(By.CSS_SELECTOR, "h2 a, h3 a")
            return node.get_attribute("href") or ""
        except NoSuchElementException:
            return ""

    def _get_image_url(self, el) -> str:
        try:
            img = el.find_element(By.CSS_SELECTOR, "img")
            return img.get_attribute("src") or ""
        except NoSuchElementException:
            return ""

    # Image download

    def _download_image(self, url: str, filename: str) -> Optional[str]:
        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            resp = requests.get(url, headers=headers, timeout=10)
            resp.raise_for_status()

            save_path = IMAGES_DIR / f"{filename}.jpg"

            with open(save_path, "wb") as f:
                f.write(resp.content)

            log.info(f"Image saved: {save_path.name}")
            return str(save_path)

        except Exception:
            return None

    # Utility

    @staticmethod
    def _slugify(text: str) -> str:
        text = re.sub(r"[^\w\s-]", "", text)
        text = re.sub(r"\s+", "_", text.strip())
        return text[:60]


# ─────────────────────────────────────────────────────────────
# Output helper
# ─────────────────────────────────────────────────────────────

def print_articles(articles: list[Article]) -> None:
    print("\n" + "=" * 60)
    print("EL PAÍS — OPINION")
    print("=" * 60)

    for art in articles:
        print(f"\n[{art.index}] {art.title_es}")
        if art.article_url:
            print(f"URL: {art.article_url}")
        if art.image_path:
            print(f"Image: {art.image_path}")
