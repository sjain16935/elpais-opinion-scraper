"""
browserstack_runner.py

Runs the El País Opinion scraper on multiple BrowserStack
browser/device combinations in parallel.

Browsers covered:
- Chrome (Windows 11)
- Firefox (Windows 11)
- Safari (macOS Ventura)
- Chrome (Samsung Galaxy S23)
- Safari (iPhone 14)

Credentials must be set using:
    BROWSERSTACK_USERNAME
    BROWSERSTACK_ACCESS_KEY
"""

import os
import time
import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed, Future
from dataclasses import dataclass, field
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.safari.options import Options as SafariOptions
from selenium.webdriver.remote.webdriver import WebDriver

from scraper import ElPaisScraper, Article

log = logging.getLogger(__name__)

# BrowserStack hub endpoint
BS_HUB = "https://{username}:{access_key}@hub-cloud.browserstack.com/wd/hub"


# Different browser/device combinations we want to test
BROWSER_CONFIGS = [
    {
        "name": "Chrome / Windows 11",
        "emoji": "🪟",
        "options": {
            "browserName": "Chrome",
            "browserVersion": "latest",
            "bstack:options": {
                "os": "Windows",
                "osVersion": "11",
            },
        },
    },
    {
        "name": "Firefox / Windows 11",
        "emoji": "🦊",
        "options": {
            "browserName": "Firefox",
            "browserVersion": "latest",
            "bstack:options": {
                "os": "Windows",
                "osVersion": "11",
            },
        },
    },
    {
        "name": "Safari / macOS Ventura",
        "emoji": "🍎",
        "options": {
            "browserName": "Safari",
            "browserVersion": "16",
            "bstack:options": {
                "os": "OS X",
                "osVersion": "Ventura",
            },
        },
    },
    {
        "name": "Chrome / Samsung Galaxy S23",
        "emoji": "📱",
        "options": {
            "browserName": "Chrome",
            "bstack:options": {
                "deviceName": "Samsung Galaxy S23",
                "osVersion": "13.0",
                "realMobile": "true",
            },
        },
    },
    {
        "name": "Safari / iPhone 14",
        "emoji": "📱",
        "options": {
            "browserName": "Safari",
            "bstack:options": {
                "deviceName": "iPhone 14",
                "osVersion": "16",
                "realMobile": "true",
            },
        },
    },
]


@dataclass
class BrowserResult:
    config_name: str
    emoji: str
    success: bool
    articles: list[Article] = field(default_factory=list)
    error: Optional[str] = None
    duration_s: float = 0.0


def _get_credentials() -> tuple[str, str]:
    """
    Reads BrowserStack credentials from environment variables.
    """
    username = os.getenv("BROWSERSTACK_USERNAME", "").strip()
    access_key = os.getenv("BROWSERSTACK_ACCESS_KEY", "").strip()

    if not username or not access_key:
        raise EnvironmentError(
            "\nBrowserStack credentials not found.\n"
            "Set BROWSERSTACK_USERNAME and BROWSERSTACK_ACCESS_KEY.\n"
            "Dashboard: https://automate.browserstack.com/dashboard\n"
        )

    return username, access_key


def _build_driver(config: dict, username: str, access_key: str, build_name: str) -> WebDriver:
    """
    Creates a Remote WebDriver session for a specific browser config.
    """
    browser_name = config["options"]["browserName"].lower()

    if browser_name == "firefox":
        options = FirefoxOptions()
    elif browser_name == "safari":
        options = SafariOptions()
    else:
        options = ChromeOptions()

    caps = dict(config["options"])
    bstack_opts = caps.get("bstack:options", {})

    # Add metadata so sessions are grouped properly in dashboard
    bstack_opts.update({
        "userName": username,
        "accessKey": access_key,
        "buildName": build_name,
        "sessionName": config["name"],
        "projectName": "browserstack",
        "debug": True,
        "consoleLogs": "info",
        "networkLogs": True,
    })

    caps["bstack:options"] = bstack_opts

    for key, value in caps.items():
        options.set_capability(key, value)

    hub_url = BS_HUB.format(username=username, access_key=access_key)
    driver = webdriver.Remote(command_executor=hub_url, options=options)
    driver.implicitly_wait(15)

    return driver


def _run_single_browser(config: dict, username: str, access_key: str, build_name: str) -> BrowserResult:
    """
    Worker task executed in a thread.
    """
    name = config["name"]
    emoji = config["emoji"]
    thread_id = threading.current_thread().name

    log.info(f"{emoji} [{thread_id}] Starting: {name}")
    start = time.time()

    driver: Optional[WebDriver] = None

    try:
        driver = _build_driver(config, username, access_key, build_name)

        scraper = ElPaisScraper(driver, timeout=25)
        articles = scraper.scrape_opinion_articles(max_articles=5)

        duration = round(time.time() - start, 1)

        _mark_session(driver, "passed", f"Scraped {len(articles)} articles")

        return BrowserResult(
            config_name=name,
            emoji=emoji,
            success=True,
            articles=articles,
            duration_s=duration,
        )

    except Exception as exc:
        duration = round(time.time() - start, 1)

        if driver:
            _mark_session(driver, "failed", str(exc)[:200])

        return BrowserResult(
            config_name=name,
            emoji=emoji,
            success=False,
            error=str(exc),
            duration_s=duration,
        )

    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass


def _mark_session(driver: WebDriver, status: str, reason: str) -> None:
    """
    Updates session status in BrowserStack dashboard.
    """
    try:
        safe_reason = reason.replace('"', "'")
        driver.execute_script(
            f'browserstack_executor: {{"action": "setSessionStatus", '
            f'"arguments": {{"status": "{status}", "reason": "{safe_reason}"}}}}'
        )
    except Exception:
        pass


def run_parallel(max_workers: int = 5) -> list[BrowserResult]:
    """
    Runs scraper on all configured browsers in parallel.
    """
    username, access_key = _get_credentials()

    build_name = (
        os.getenv("BROWSERSTACK_BUILD_NAME", "browserstack")
        + f"_{int(time.time())}"
    )

    results: list[BrowserResult] = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        future_to_config = {
            pool.submit(
                _run_single_browser,
                cfg, username, access_key, build_name
            ): cfg
            for cfg in BROWSER_CONFIGS
        }

        for future in as_completed(future_to_config):
            cfg = future_to_config[future]
            try:
                result = future.result()
                results.append(result)
            except Exception as exc:
                results.append(BrowserResult(
                    config_name=cfg["name"],
                    emoji=cfg["emoji"],
                    success=False,
                    error=str(exc),
                ))

    _print_summary(results, build_name)
    return results


def _print_summary(results: list[BrowserResult], build_name: str) -> None:
    passed = [r for r in results if r.success]
    failed = [r for r in results if not r.success]

    print("\n" + "=" * 60)
    print("BrowserStack Run Summary")
    print(f"Build: {build_name}")
    print("=" * 60)
    print(f"Passed: {len(passed)}/{len(results)}")
    print(f"Failed: {len(failed)}/{len(results)}\n")

    for r in sorted(results, key=lambda x: x.config_name):
        status = "PASS" if r.success else "FAIL"
        print(f"{r.emoji} {status} - {r.config_name} ({r.duration_s}s)")
        if r.error:
            print(f"   Error: {r.error[:100]}")
        if r.success:
            print(f"   Articles scraped: {len(r.articles)}")

    print("\nDashboard:")
    print("https://automate.browserstack.com/builds")
    print("=" * 60)


if __name__ == "__main__":
    import sys
    from dotenv import load_dotenv

    load_dotenv()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )

    try:
        results = run_parallel()
        failed = [r for r in results if not r.success]
        sys.exit(1 if failed else 0)
    except EnvironmentError as exc:
        print(exc)
        sys.exit(2)
