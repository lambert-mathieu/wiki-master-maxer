"""Settings: site URL, local paths, delays and timeouts."""

from pathlib import Path

URL = "https://www.wiki-masters.com/pulls"

ROOT_DIR = Path(__file__).resolve().parent.parent
PROFILE_DIR = ROOT_DIR / "chrome_profile"  # logged-in Chrome profile, reused between runs
DEBUG_DIR = ROOT_DIR / "debug"  # HTML + screenshot snapshots saved when something goes wrong

type Range = tuple[float, float]

# Random delay ranges, in seconds, so the clicks happen at a human pace.
PAGE_SETTLE: Range = (3, 5)  # after the page loads
BEFORE_OPEN: Range = (1.5, 3.5)  # before clicking "Ouvrir"
OPEN_ANIMATION: Range = (4, 6)  # pack opening animation
VIEW_CARD: Range = (2, 4)  # time spent on each card
BEFORE_CONTINUE: Range = (1, 2.5)  # before clicking "Continuer"
BETWEEN_PACKS: Range = (4, 8)  # before the next pack
BEFORE_CLICK: Range = (0.3, 0.8)  # after scrolling an element into view

# Waiting for the next pack (loop mode).
AFTER_TIMER: Range = (15, 60)  # extra wait once the "Prochain dans" countdown ends
NO_TIMER_RECHECK: Range = (60, 120)  # recheck interval when no countdown is shown
MAX_SLEEP = 15 * 60  # never sleep longer than this without reloading the page
CRASH_RETRY: Range = (30, 90)  # wait before restarting Chrome after an error

# Timeouts, in seconds.
ELEMENT_TIMEOUT = 20  # waiting for an element to appear
CONTINUE_TIMEOUT = 10  # waiting for "Continuer" to become enabled
LOGIN_TIMEOUT = 5 * 60  # waiting for a manual login (visible mode only)
HUMAN_CHECK_TIMEOUT = 10 * 60  # waiting for you to complete the site's human check

MAX_DEBUG_FILES = 40  # debug/ keeps only this many newest files

HEADLESS_WINDOW_SIZE = "1600,1000"
