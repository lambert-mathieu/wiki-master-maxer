"""The pack-opening flow: open, step through the cards, continue, wait for the next pack."""

import logging
import random
import time

from selenium.webdriver.remote.webdriver import WebDriver

import config
from browser import click, save_snapshot
from errors import FlowError, HumanCheckPending
from page import PullsPage
from timing import format_duration, pause, wait_until

log = logging.getLogger(__name__)


class PackOpener:
    def __init__(self, driver: WebDriver, headless: bool) -> None:
        self.driver = driver
        self.headless = headless
        self.page = PullsPage(driver, headless)

    def load(self) -> None:
        self.page.load()

    def open_available(self, limit: int | None = None, dry_run: bool = False) -> None:
        """Open every available pack (at most `limit`). Raises FlowError if the page misbehaves."""
        self._finish_leftover_reveal()

        counter = self.page.wait_for_counter()
        log.info("Packs available: %s", counter)
        to_open = counter.available if limit is None else min(counter.available, limit)
        if to_open <= 0:
            log.info("Nothing to open.")
            return

        if dry_run:
            self.page.wait_for_open_button()
            log.info("[dry run] Found the 'Ouvrir' button, would open %d pack(s).", to_open)
            return

        for i in range(1, to_open + 1):
            if i > 1:
                pause(config.BETWEEN_PACKS, "(between packs)")
            log.info("Pack %d/%d: opening", i, to_open)
            self._open_one()

            new_counter = self.page.wait_for_counter()
            if new_counter.available >= counter.available:
                raise FlowError(
                    f"Counter did not go down ({new_counter}), stopping to be safe.",
                    "counter-stuck",
                )
            counter = new_counter
            log.info("  Packs left: %s", counter)
            if counter.available <= 0:
                break
        log.info("Done.")

    def wait_for_next_pack(self) -> None:
        """Sleep until the "Prochain dans" countdown runs out (plus a random margin)."""
        countdown = self.page.next_pack_in()
        if countdown:
            text, seconds = countdown
            wait = min(seconds + random.uniform(*config.AFTER_TIMER), config.MAX_SLEEP)
            log.info("Next pack in %s, sleeping %s", text, format_duration(wait))
        else:
            wait = random.uniform(*config.NO_TIMER_RECHECK)
            log.info("No countdown shown, checking again in %s", format_duration(wait))
        time.sleep(wait)

    def report(self, error: FlowError) -> None:
        log.warning("%s", error)
        if isinstance(error, HumanCheckPending):
            log.warning("Pack not opened, will retry later.")
        save_snapshot(self.driver, error.snapshot)

    def _open_one(self) -> None:
        button = self.page.wait_for_open_button()
        pause(config.BEFORE_OPEN, "(before Ouvrir)")
        click(self.driver, button)
        pause(config.OPEN_ANIMATION, "(opening animation)")
        self._handle_human_check()

        try:
            self._go_through_reveal()
        except FlowError as e:
            # The pack is spent as soon as "Ouvrir" is clicked, so a broken reveal loses nothing.
            log.warning("  %s Reloading the page.", e)
            save_snapshot(self.driver, e.snapshot)
            self.page.load()
            self._finish_leftover_reveal()

    def _handle_human_check(self) -> None:
        """Wait for you to complete the site's human check, if it's showing.

        This is deliberately left to a person: the script never interacts with the check.
        """
        if not self.page.human_check_shown():
            return
        if self.headless:
            raise HumanCheckPending(
                "Human check shown. It can't be completed in headless mode, "
                "run without --headless.",
                "human-check",
            )
        log.warning(
            "\aHuman check shown: complete it in the browser window (waiting up to %d min).",
            config.HUMAN_CHECK_TIMEOUT // 60,
        )
        done = wait_until(
            lambda: not self.page.human_check_shown(), config.HUMAN_CHECK_TIMEOUT, interval=2
        )
        if not done:
            raise HumanCheckPending("Human check not completed in time.", "human-check")
        log.info("Human check done, continuing.")

    def _finish_leftover_reveal(self) -> None:
        if self.page.reveal_progress():
            log.info("A pack reveal is already on screen, finishing it first.")
            self._go_through_reveal()

    def _go_through_reveal(self) -> None:
        """Step through every card with the ">" arrow, then click "Continuer"."""
        progress = self.page.wait_for_reveal()
        for _ in range(progress.total * 2):  # bounded in case the arrow stops working
            log.info("  Card %d/%d", progress.current, progress.total)
            pause(config.VIEW_CARD, "(viewing card)")
            if progress.done:
                break
            click(self.driver, self.page.next_card_button())
            time.sleep(0.5)
            progress = self.page.reveal_progress() or progress
        else:
            raise FlowError("Stuck on the card reveal screen.", "reveal-stuck")

        button = self.page.wait_for_continue_button()
        pause(config.BEFORE_CONTINUE, "(before Continuer)")
        click(self.driver, button)
        self.page.wait_for_counter()
