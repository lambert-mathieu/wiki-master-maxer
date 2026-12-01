# wiki-master-maxer

Automatically opens your card packs on [WikiMasters](https://www.wiki-masters.com/pulls), at a human pace.

The script drives a real Chrome window, using a Chrome profile that stays logged in between runs. For each pack it does what you would do by hand:

1. Clicks **Ouvrir**.
2. Steps through the 5 cards with the **›** arrow.
3. Clicks **Continuer**.

Every step has a random delay. Once no packs are left, the script reads the **Prochain dans m:ss** countdown, sleeps until the next pack arrives, and starts again. By default it runs until you stop it.

## Requirements

- Windows, macOS or Linux with **Google Chrome** installed
- [uv](https://docs.astral.sh/uv/)

## Setup

```sh
uv sync
```

The first time, run the script with a visible browser and log in to WikiMasters in the window that opens. The session is saved in `chrome_profile/` and reused on later runs:

```sh
uv run src/main.py --once --dry-run
```

## Usage

```sh
uv run src/main.py                     # open all packs, then wait for new ones forever
uv run src/main.py --headless          # same, without a browser window
uv run src/main.py --once              # open the available packs once and stop
uv run src/main.py --once --limit 3    # open at most 3 packs
uv run src/main.py --dry-run           # only read the counter, open nothing
uv run src/main.py -v                  # also log every random pause
```

Press **Ctrl+C** to stop.

Example output:

```
[11:57:35] Packs available: 7/10
[11:57:35] Pack 1/7: opening
[11:57:48]   Card 1/5
...
[11:58:10]   Packs left: 6/10
...
[12:01:02] Next pack in 7:28, sleeping 7m52s
```

## The human check

Sometimes the site shows a **"Vérification rapide — Verify you are human"** dialog after you click **Ouvrir**. When it does:

- **With a browser window:** the script beeps and waits up to 10 minutes for you to complete the check, then continues with that pack.
- **With `--headless`:** nobody can complete the check, so the script skips the round and tries again with the next pack.

The pack is not spent until the check passes. The script never interacts with the check itself. If you want it to run unattended for long periods, use the visible browser so you can complete a check when one appears.

## When something goes wrong

- If the page doesn't look as expected, the script saves the HTML and a screenshot to `debug/` and continues or retries. Only the 40 newest files are kept.
- In loop mode, if Chrome crashes or the network drops, the script restarts Chrome after 30–90 seconds.
- If the session has expired, run once without `--headless` and log in again.
- Only one Chrome can use `chrome_profile/` at a time, so don't run two copies at once.

## Configuration

Delays, timeouts and paths are all in [src/config.py](src/config.py). For example, `VIEW_CARD = (2, 4)` means each card stays on screen for a random 2 to 4 seconds.

## Project layout

```
src/
  main.py      entry point: command-line options, run once or forever
  opener.py    the pack-opening flow (open, reveal, continue, wait for the next pack)
  page.py      how the /pulls page looks: finds elements by their visible text
  browser.py   starting Chrome, clicking, debug snapshots
  timing.py    random pauses, waiting helpers, countdown parsing
  errors.py    exceptions
  config.py    URL, paths, delays and timeouts
```

## Development

```sh
uv run ruff check src     # lint
uv run ruff format src    # format
```
