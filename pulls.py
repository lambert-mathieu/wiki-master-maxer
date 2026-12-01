import argparse
import os
import random
import time

import undetected_chromedriver as uc
from selenium.common.exceptions import WebDriverException

URL = "https://www.wiki-masters.com/pulls"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILE_DIR = os.path.join(BASE_DIR, "chrome_profile")
DEBUG_DIR = os.path.join(BASE_DIR, "debug")

# Random delay ranges, in seconds.
PAGE_SETTLE = (3, 5)        # after the page loads
BEFORE_OPEN = (1.5, 3.5)    # hesitation before clicking "Ouvrir"
OPEN_ANIMATION = (4, 6)     # pack opening animation
VIEW_CARD = (2, 4)          # time spent looking at each card
BEFORE_CONTINUE = (1, 2.5)  # before clicking "Continuer"
BETWEEN_PACKS = (4, 8)      # pause before the next pack

LOGIN_TIMEOUT = 300         # seconds to wait for a manual login (visible mode only)
WAIT_TIMEOUT = 20           # seconds to wait for an element to show up

# Pack screen: "<N> / <M>" inside the box labelled "paquets disponibles".
# Returns [available, max] or null.
JS_READ_COUNTER = r"""
const box = [...document.querySelectorAll('main *')]
  .filter(el => el.getClientRects().length
    && /paquets?\s+disponibles?/i.test(el.innerText || '')
    && /\d+\s*\/\s*\d+/.test(el.innerText || ''))
  .sort((a, b) => a.innerText.length - b.innerText.length)[0];
const m = box && box.innerText.match(/(\d+)\s*\/\s*(\d+)/);
return m ? [+m[1], +m[2]] : null;
"""

# Pack screen: the button labelled exactly "Ouvrir".
JS_FIND_OPEN_BUTTON = r"""
return [...document.querySelectorAll('main button')].find(el =>
  el.getClientRects().length && !el.disabled && (el.innerText || '').trim() === 'Ouvrir'
) || null;
"""

# Reveal screen: "Carte <i> / <n>". Returns [i, n] or null.
JS_READ_PROGRESS = r"""
const main = document.querySelector('main');
const m = main && (main.innerText || '').match(/Carte\s*(\d+)\s*\/\s*(\d+)/);
return m ? [+m[1], +m[2]] : null;
"""

# Reveal screen: the ">" arrow, which is the button right after the row of
# empty dot buttons.
JS_FIND_NEXT_BUTTON = r"""
const dots = [...document.querySelectorAll('main div')].find(d => {
  const kids = [...d.children];
  return kids.length >= 2 && kids.every(k => k.tagName === 'BUTTON' && !k.innerText.trim());
});
const next = dots && dots.nextElementSibling;
return next && next.tagName === 'BUTTON' && !next.disabled ? next : null;
"""

# Reveal screen: "Continuer", enabled once every card has been seen.
JS_FIND_CONTINUE_BUTTON = r"""
return [...document.querySelectorAll('main button')].find(el =>
  el.getClientRects().length && !el.disabled && /^continuer$/i.test((el.innerText || '').trim())
) || null;
"""


def pause(rng, why=""):
    s = random.uniform(*rng)
    print(f"    ... {s:.1f}s {why}".rstrip())
    time.sleep(s)


def wait_for(driver, script, timeout=WAIT_TIMEOUT):
    deadline = time.time() + timeout
    while True:
        result = driver.execute_script(script)
        if result:
            return result
        if time.time() > deadline:
            return None
        time.sleep(0.5)


def dump_debug(driver, label):
    os.makedirs(DEBUG_DIR, exist_ok=True)
    base = os.path.join(DEBUG_DIR, f"{time.strftime('%Y%m%d-%H%M%S')}-{label}")
    try:
        with open(base + ".html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        driver.save_screenshot(base + ".png")
        print(f"  Debug snapshot saved: {base}.html / .png")
    except WebDriverException as e:
        print(f"  Could not save debug snapshot: {e}")


def click(driver, el):
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
    time.sleep(random.uniform(0.3, 0.8))
    try:
        el.click()
    except WebDriverException:
        driver.execute_script("arguments[0].click();", el)


def ensure_logged_in(driver, headless):
    if "/login" not in driver.current_url:
        return
    if headless:
        raise SystemExit("Not logged in. Run once without --headless and log in in the browser window.")
    print(f"Not logged in. Log in in the browser window (waiting up to {LOGIN_TIMEOUT}s)...")
    deadline = time.time() + LOGIN_TIMEOUT
    while "/login" in driver.current_url:
        if time.time() > deadline:
            raise SystemExit("Timed out waiting for login.")
        time.sleep(2)
    print("Logged in.")
    driver.get(URL)


def go_through_reveal(driver):
    """Step through every card of an opened pack, then click 'Continuer'.
    Returns True once back on the pack screen."""
    progress = wait_for(driver, JS_READ_PROGRESS)
    if not progress:
        print("  Reveal screen did not show up.")
        dump_debug(driver, "no-reveal")
        return False

    while True:
        current, total = driver.execute_script(JS_READ_PROGRESS) or progress
        print(f"  Card {current}/{total}")
        pause(VIEW_CARD, "(viewing card)")
        if current >= total:
            break
        nxt = driver.execute_script(JS_FIND_NEXT_BUTTON)
        if not nxt:
            print("  Could not find the next-card arrow.")
            dump_debug(driver, "no-next")
            return False
        click(driver, nxt)
        time.sleep(0.5)

    cont = wait_for(driver, JS_FIND_CONTINUE_BUTTON, timeout=10)
    if not cont:
        print("  'Continuer' did not become available.")
        dump_debug(driver, "no-continue")
        return False
    pause(BEFORE_CONTINUE, "(before Continuer)")
    click(driver, cont)
    return wait_for(driver, JS_READ_COUNTER) is not None


def back_to_pack_screen(driver):
    """Fallback when the reveal flow breaks: the pack is already credited, so just reload."""
    print("  Reloading the pack page.")
    driver.get(URL)
    pause(PAGE_SETTLE, "(page settle)")
    if driver.execute_script(JS_READ_PROGRESS):
        go_through_reveal(driver)


def open_packs(driver, dry_run=False, limit=None):
    # A reveal left over from an earlier run: finish it first.
    if driver.execute_script(JS_READ_PROGRESS):
        print("A pack reveal is already on screen, finishing it first.")
        if not go_through_reveal(driver):
            back_to_pack_screen(driver)

    counter = wait_for(driver, JS_READ_COUNTER)
    if not counter:
        print("Could not find the 'paquets disponibles' counter.")
        dump_debug(driver, "no-counter")
        return
    available, maximum = counter
    print(f"Packs available: {available}/{maximum}")

    to_open = available if limit is None else min(available, limit)
    if to_open <= 0:
        print("Nothing to open.")
        return

    for i in range(1, to_open + 1):
        btn = wait_for(driver, JS_FIND_OPEN_BUTTON)
        if not btn:
            print("Could not find the 'Ouvrir' button.")
            dump_debug(driver, "no-open-button")
            return
        if dry_run:
            print(f"[dry run] Found the 'Ouvrir' button, would open {to_open} pack(s).")
            return

        print(f"Pack {i}/{to_open}: opening")
        pause(BEFORE_OPEN, "(before Ouvrir)")
        click(driver, btn)
        pause(OPEN_ANIMATION, "(opening animation)")

        if not go_through_reveal(driver):
            back_to_pack_screen(driver)

        counter = wait_for(driver, JS_READ_COUNTER)
        if not counter:
            print("Counter not found after opening.")
            dump_debug(driver, "counter-lost")
            return
        if counter[0] >= available:
            print(f"  Counter did not go down ({counter[0]}/{counter[1]}), stopping to be safe.")
            dump_debug(driver, "counter-stuck")
            return
        available = counter[0]
        print(f"  Packs left: {available}/{counter[1]}")
        if available <= 0:
            break
        if i < to_open:
            pause(BETWEEN_PACKS, "(between packs)")

    print("Done.")


def main():
    parser = argparse.ArgumentParser(description="Open available WikiMasters packs.")
    parser.add_argument("--headless", action="store_true",
                        help="run Chrome without a window (profile must already be logged in)")
    parser.add_argument("--dry-run", action="store_true",
                        help="only read the counter and find the button, don't open anything")
    parser.add_argument("--limit", type=int, default=None,
                        help="open at most this many packs")
    args = parser.parse_args()

    options = uc.ChromeOptions()
    options.add_argument(f"--user-data-dir={PROFILE_DIR}")
    if args.headless:
        options.add_argument("--window-size=1600,1000")

    driver = uc.Chrome(options=options, headless=args.headless)
    try:
        driver.get(URL)
        ensure_logged_in(driver, args.headless)
        print("Opened:", driver.current_url)
        pause(PAGE_SETTLE, "(page settle)")
        open_packs(driver, dry_run=args.dry_run, limit=args.limit)
        if not args.headless:
            input("Press Enter to close the browser...")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
