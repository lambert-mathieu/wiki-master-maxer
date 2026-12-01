"""Starting Chrome and generic page interactions."""

import logging
import time

import undetected_chromedriver as uc
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement

import config
from timing import pause

log = logging.getLogger(__name__)


def start_browser(headless: bool) -> WebDriver:
    options = uc.ChromeOptions()
    options.add_argument(f"--user-data-dir={config.PROFILE_DIR}")
    if headless:
        options.add_argument(f"--window-size={config.HEADLESS_WINDOW_SIZE}")
    return uc.Chrome(options=options, headless=headless)


def quit_browser(driver: WebDriver) -> None:
    try:
        driver.quit()
    except Exception:  # undetected_chromedriver can raise OSError on Windows while cleaning up
        log.debug("Error while closing Chrome", exc_info=True)


def click(driver: WebDriver, element: WebElement) -> None:
    """Scroll the element into view and click it, falling back to a JS click if it's covered."""
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    pause(config.BEFORE_CLICK)
    try:
        element.click()
    except WebDriverException:
        driver.execute_script("arguments[0].click();", element)


def save_snapshot(driver: WebDriver, label: str) -> None:
    """Save the page HTML and a screenshot to debug/, keeping only the newest files."""
    config.DEBUG_DIR.mkdir(exist_ok=True)
    base = config.DEBUG_DIR / f"{time.strftime('%Y%m%d-%H%M%S')}-{label}"
    try:
        base.with_suffix(".html").write_text(driver.page_source, encoding="utf-8")
        driver.save_screenshot(str(base.with_suffix(".png")))
        log.info("  Debug snapshot saved: %s.html / .png", base)
    except WebDriverException as e:
        log.warning("  Could not save debug snapshot: %s", e.msg)

    for old in sorted(config.DEBUG_DIR.iterdir())[: -config.MAX_DEBUG_FILES]:
        old.unlink()
