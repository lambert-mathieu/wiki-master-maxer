"""Entry point: open available WikiMasters packs, then keep waiting for new ones."""

import argparse
import logging
import random
import sys
import time

import config
from browser import quit_browser, start_browser
from errors import FlowError, LoginRequired
from opener import PackOpener
from timing import format_duration

log = logging.getLogger("main")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Open available WikiMasters packs, then keep waiting for new ones forever."
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="run Chrome without a window (profile must already be logged in)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="open the available packs once and stop, instead of looping forever",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="only read the counter and find the button, don't open anything (implies --once)",
    )
    parser.add_argument(
        "--limit", type=int, default=None, help="open at most this many packs per round"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="also log every random pause")
    return parser.parse_args()


def setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="[%(asctime)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    for noisy in ("selenium", "urllib3", "undetected_chromedriver", "websockets"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def run_once(args: argparse.Namespace) -> None:
    driver = start_browser(args.headless)
    try:
        opener = PackOpener(driver, args.headless)
        opener.load()
        try:
            opener.open_available(limit=args.limit, dry_run=args.dry_run)
        except FlowError as e:
            opener.report(e)
        if not args.headless:
            input("Press Enter to close the browser...")
    finally:
        quit_browser(driver)


def run_forever(args: argparse.Namespace) -> None:
    """Open packs, sleep until the next one, reload, repeat. Restarts Chrome after errors."""
    while True:
        driver = None
        try:
            driver = start_browser(args.headless)
            opener = PackOpener(driver, args.headless)
            opener.load()
            while True:
                try:
                    opener.open_available(limit=args.limit)
                except FlowError as e:
                    opener.report(e)
                opener.wait_for_next_pack()
                log.info("Reloading the pack page")
                opener.load()
        except LoginRequired:
            raise
        except Exception as e:
            first_line = (str(e).strip().splitlines() or [""])[0]
            log.error("Error: %s: %s", type(e).__name__, first_line)
        finally:
            if driver:
                quit_browser(driver)

        wait = random.uniform(*config.CRASH_RETRY)
        log.info("Restarting Chrome in %s", format_duration(wait))
        time.sleep(wait)


def main() -> None:
    args = parse_args()
    setup_logging(args.verbose)
    try:
        if args.once or args.dry_run:
            run_once(args)
        else:
            run_forever(args)
    except LoginRequired as e:
        log.error("%s", e)
        sys.exit(1)
    except KeyboardInterrupt:
        log.info("Stopped.")


if __name__ == "__main__":
    main()
