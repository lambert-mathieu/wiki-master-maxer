"""Everything that knows what the WikiMasters /pulls page looks like.

Elements are located by their visible (French) text rather than CSS classes, which are
Tailwind utility classes and change often. If the site changes, this is the file to update.
"""

import logging
import time
from dataclasses import dataclass

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement

import config
from errors import FlowError, LoginRequired
from timing import parse_countdown, pause, wait_until

log = logging.getLogger(__name__)

# The box on the pack screen holding "<N> / <M>", "paquets disponibles" and
# "Prochain dans m:ss". Defines `box` for the scripts below.
_JS_COUNTER_BOX = r"""
const box = [...document.querySelectorAll('main *')]
  .filter(el => el.getClientRects().length
    && /paquets?\s+disponibles?/i.test(el.innerText || '')
    && /\d+\s*\/\s*\d+/.test(el.innerText || ''))
  .sort((a, b) => a.innerText.length - b.innerText.length)[0];
"""

_JS_COUNTER = (
    _JS_COUNTER_BOX
    + r"""
const m = box && box.innerText.match(/(\d+)\s*\/\s*(\d+)/);
return m ? [+m[1], +m[2]] : null;
"""
)

_JS_NEXT_PACK_IN = (
    _JS_COUNTER_BOX
    + r"""
const m = box && box.innerText.match(/prochain\s+dans\s*(\d+(?::\d+)+)/i);
return m ? m[1] : null;
"""
)

_JS_OPEN_BUTTON = r"""
return [...document.querySelectorAll('main button')].find(el =>
  el.getClientRects().length && !el.disabled && (el.innerText || '').trim() === 'Ouvrir'
) || null;
"""

# Cloudflare Turnstile dialog ("Vérification rapide") that can appear after clicking "Ouvrir".
_JS_HUMAN_CHECK_SHOWN = r"""
if (/v[ée]rification rapide|verify you are human/i.test(document.body.innerText || '')) return true;
return [...document.querySelectorAll('iframe')].some(f =>
  /challenges\.cloudflare\.com/.test(f.src || '') && f.getClientRects().length);
"""

# Reveal screen header: "Carte <i> / <n>".
_JS_REVEAL_PROGRESS = r"""
const main = document.querySelector('main');
const m = main && (main.innerText || '').match(/Carte\s*(\d+)\s*\/\s*(\d+)/);
return m ? [+m[1], +m[2]] : null;
"""

# Reveal screen ">" arrow: the button right after the row of empty dot buttons.
_JS_NEXT_CARD_BUTTON = r"""
const dots = [...document.querySelectorAll('main div')].find(d => {
  const kids = [...d.children];
  return kids.length >= 2 && kids.every(k => k.tagName === 'BUTTON' && !k.innerText.trim());
});
const next = dots && dots.nextElementSibling;
return next && next.tagName === 'BUTTON' && !next.disabled ? next : null;
"""

# Reveal screen "Continuer", enabled once every card has been seen.
_JS_CONTINUE_BUTTON = r"""
return [...document.querySelectorAll('main button')].find(el =>
  el.getClientRects().length && !el.disabled && /^continuer$/i.test((el.innerText || '').trim())
) || null;
"""


@dataclass(frozen=True)
class Counter:
    available: int
    maximum: int

    def __str__(self) -> str:
        return f"{self.available}/{self.maximum}"


@dataclass(frozen=True)
class RevealProgress:
    current: int
    total: int

    @property
    def done(self) -> bool:
        return self.current >= self.total


class PullsPage:
    def __init__(self, driver: WebDriver, headless: bool) -> None:
        self.driver = driver
        self.headless = headless

    def _run(self, script: str):
        return self.driver.execute_script(script)

    # --- Navigation -------------------------------------------------------------------

    def load(self) -> None:
        """Open the pulls page, waiting for a manual login if needed."""
        self.driver.get(config.URL)
        if self._on_login_page():
            self._wait_for_login()
            self.driver.get(config.URL)
        pause(config.PAGE_SETTLE, "(page settle)")

    def _on_login_page(self) -> bool:
        return "/login" in self.driver.current_url

    def _wait_for_login(self) -> None:
        if self.headless:
            raise LoginRequired(
                "Not logged in. Run once without --headless and log in in the browser window."
            )
        log.info(
            "Not logged in. Log in in the browser window (waiting up to %d min)...",
            config.LOGIN_TIMEOUT // 60,
        )
        deadline = time.monotonic() + config.LOGIN_TIMEOUT
        while self._on_login_page():
            if time.monotonic() > deadline:
                raise LoginRequired("Timed out waiting for login.")
            time.sleep(2)
        log.info("Logged in.")

    # --- Pack screen ------------------------------------------------------------------

    def counter(self) -> Counter | None:
        result = self._run(_JS_COUNTER)
        return Counter(*result) if result else None

    def wait_for_counter(self) -> Counter:
        counter = wait_until(self.counter, config.ELEMENT_TIMEOUT)
        if counter is None:
            raise FlowError("Could not find the 'paquets disponibles' counter.", "no-counter")
        return counter

    def next_pack_in(self) -> tuple[str, int] | None:
        """The "Prochain dans" countdown as (text, seconds), or None when not shown."""
        text = self._run(_JS_NEXT_PACK_IN)
        return (text, parse_countdown(text)) if text else None

    def wait_for_open_button(self) -> WebElement:
        button = wait_until(lambda: self._run(_JS_OPEN_BUTTON), config.ELEMENT_TIMEOUT)
        if button is None:
            raise FlowError("Could not find the 'Ouvrir' button.", "no-open-button")
        return button

    def human_check_shown(self) -> bool:
        return bool(self._run(_JS_HUMAN_CHECK_SHOWN))

    # --- Reveal screen ----------------------------------------------------------------

    def reveal_progress(self) -> RevealProgress | None:
        result = self._run(_JS_REVEAL_PROGRESS)
        return RevealProgress(*result) if result else None

    def wait_for_reveal(self) -> RevealProgress:
        progress = wait_until(self.reveal_progress, config.ELEMENT_TIMEOUT)
        if progress is None:
            raise FlowError("The card reveal screen did not show up.", "no-reveal")
        return progress

    def next_card_button(self) -> WebElement:
        button = self._run(_JS_NEXT_CARD_BUTTON)
        if button is None:
            raise FlowError("Could not find the next-card arrow.", "no-next")
        return button

    def wait_for_continue_button(self) -> WebElement:
        button = wait_until(lambda: self._run(_JS_CONTINUE_BUTTON), config.CONTINUE_TIMEOUT)
        if button is None:
            raise FlowError("'Continuer' did not become available.", "no-continue")
        return button
