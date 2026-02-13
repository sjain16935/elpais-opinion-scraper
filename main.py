"""
main.py

Entry point for the El País Opinion scraper.

Flow:
1. Scrape articles
2. Translate titles
3. Run basic text analysis

Run locally:
    python main.py

Run on BrowserStack:
    python main.py --browserstack
"""

import argparse
import logging
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables (.env) before anything else
load_dotenv(Path(__file__).parent / ".env", override=False)

from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium import webdriver

from scraper import ElPaisScraper, Article, print_articles
from translator import translate_titles
from text_analysis import analyse_titles
from browserstack_runner import run_parallel


# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════════════
# Local driver setup
# ══════════════════════════════════════════════════════════════════════════════

def build_local_driver():
    """
    Creates a headless Chrome driver for local execution.
    """

    import os
    import glob
    from selenium.webdriver.chrome.service import Service

    options = ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--lang=es-ES")

    # Reduce unnecessary Chrome logs
    options.add_argument("--log-level=3")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])
    options.add_experimental_option(
        "prefs", {"intl.accept_languages": "es,es-ES"}
    )

    driver_path = None

    # Try to reuse chromedriver if already downloaded in .wdm cache
    home = os.path.expanduser("~")
    search_pattern = os.path.join(
        home, ".wdm", "drivers", "chromedriver", "**", "chromedriver.exe"
    )
    matches = glob.glob(search_pattern, recursive=True)

    if matches:
        matches.sort(reverse=True)
        driver_path = matches[0]
        log.info(f"Using cached chromedriver: {driver_path}")

    # Fallback to Selenium's built-in driver manager
    if driver_path and os.path.isfile(driver_path):
        service = Service(executable_path=driver_path)
        driver = webdriver.Chrome(service=service, options=options)
    else:
        log.info("No cached driver found — using Selenium manager")
        driver = webdriver.Chrome(options=options)

    driver.implicitly_wait(10)
    log.info("Local ChromeDriver started (headless)")
    return driver


def run_local() -> list[Article]:
    """
    Runs the full pipeline locally:
    scrape → translate → analyse
    """
    log.info("═" * 60)
    log.info("EL PAÍS OPINION SCRAPER — LOCAL RUN")
    log.info("═" * 60)

    driver = None
    articles: list[Article] = []

    try:
        # Step 1 — Scraping
        log.info("\nSTEP 1 — Web Scraping")
        driver = build_local_driver()
        scraper = ElPaisScraper(driver, timeout=10)
        articles = scraper.scrape_opinion_articles(max_articles=5)

        if not articles:
            log.error("No articles were scraped.")
            return []

        print_articles(articles)

        # Step 2 — Translation
        log.info("\nSTEP 2 — Translation (ES → EN)")
        spanish_titles = [art.title_es for art in articles]
        english_titles = translate_titles(spanish_titles)

        for art, en_title in zip(articles, english_titles):
            art.title_en = en_title

        print("\n" + "═" * 60)
        print("TRANSLATED TITLES (Spanish → English)")
        print("═" * 60)
        for art in articles:
            print(f"\n[{art.index}] ES: {art.title_es}")
            print(f"    EN: {art.title_en}")
        print()

        # Step 3 — Text Analysis
        log.info("\nSTEP 3 — Text Analysis")
        analyse_titles(english_titles, min_count=2)

    except AssertionError as exc:
        log.error(f"Language validation failed: {exc}")
        sys.exit(1)
    except KeyboardInterrupt:
        log.info("Interrupted by user.")
        sys.exit(0)
    except Exception as exc:
        log.exception(f"Unexpected error: {exc}")
        sys.exit(1)
    finally:
        if driver:
            driver.quit()
            log.info("WebDriver closed")

    log.info("Local run completed")
    return articles


# ══════════════════════════════════════════════════════════════════════════════
# BrowserStack execution
# ══════════════════════════════════════════════════════════════════════════════

def run_browserstack() -> None:
    """
    Runs the scraper across multiple BrowserStack sessions in parallel.
    """
    log.info("═" * 60)
    log.info("EL PAÍS OPINION SCRAPER — BROWSERSTACK RUN")
    log.info("═" * 60)

    try:
        # Step 1 — Parallel scraping
        log.info("\nSTEP 1 — Parallel BrowserStack Scraping")
        results = run_parallel(max_workers=5)

        articles: list[Article] = []

        # Use first successful session for translation + analysis
        for result in results:
            if result.success and result.articles:
                articles = result.articles
                log.info(f"Using results from: {result.config_name}")
                break

        if not articles:
            log.error("All BrowserStack sessions failed.")
            sys.exit(1)

        # Step 2 — Translation
        log.info("\nSTEP 2 — Translation (ES → EN)")
        spanish_titles = [art.title_es for art in articles]
        english_titles = translate_titles(spanish_titles)

        for art, en_title in zip(articles, english_titles):
            art.title_en = en_title

        print("\n" + "═" * 60)
        print("TRANSLATED TITLES (Spanish → English)")
        print("═" * 60)
        for art in articles:
            print(f"\n[{art.index}] ES: {art.title_es}")
            print(f"    EN: {art.title_en}")
        print()

        # Step 3 — Text Analysis
        log.info("\nSTEP 3 — Text Analysis")
        analyse_titles(english_titles, min_count=2)

    except EnvironmentError as exc:
        print(exc)
        sys.exit(2)
    except KeyboardInterrupt:
        log.info("Interrupted by user.")
        sys.exit(0)
    except Exception as exc:
        log.exception(f"Unexpected error: {exc}")
        sys.exit(1)


# ══════════════════════════════════════════════════════════════════════════════
# CLI
# ══════════════════════════════════════════════════════════════════════════════

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="El País Opinion Scraper",
    )

    parser.add_argument(
        "--browserstack",
        action="store_true",
        help="Run via BrowserStack (credentials required in .env)",
    )

    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()

    start = time.time()

    if args.browserstack:
        run_browserstack()
    else:
        run_local()

    elapsed = round(time.time() - start, 1)
    log.info(f"Total runtime: {elapsed}s")
