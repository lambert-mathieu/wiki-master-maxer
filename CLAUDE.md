# CLAUDE.md

This script opens WikiMasters card packs (https://www.wiki-masters.com/pulls) automatically. It uses undetected-chromedriver with a persistent, logged-in Chrome profile. Python 3.13, managed with uv.

## Commands

- Run: `uv run src/main.py` (loops forever). Flags: `--headless`, `--once`, `--limit N`, `--dry-run`, `-v`.
- Lint and format: `uv run ruff check src` and `uv run ruff format src`. Run both after any change.
- There are no automated tests.

## Layout

All Python code is in `src/` as flat modules, run as `src/main.py` with plain imports such as `import config`, not as a package. `main.py` is the entry point. `opener.py` holds the flow. `page.py` holds all DOM knowledge. `browser.py` has Chrome helpers. `timing.py` has delays and waits. `config.py` has settings. `errors.py` has the exceptions. See README.md for details.

Paths in `config.py` resolve from the repo root: `chrome_profile/` and `debug/` live at the root, not in `src/`.

## Rules

- **Never make direct HTTP requests to the site** (curl, WebFetch, requests). To see a page, open it through undetected Chrome with `chrome_profile/`. That profile is logged in; a plain request is just redirected to `/login`. Put throwaway inspection scripts in the scratchpad, `import` the modules from `src/`, and save `page_source` and screenshots.
- **A real run spends packs.** Packs are a limited resource that refills about every 10 minutes, and a pack is spent as soon as "Ouvrir" is clicked. Use `--dry-run` to check detection. Open packs only when the change needs it, and then with `--once --limit 1`.
- **Never automate the human check** (the Cloudflare Turnstile "Vérification rapide" dialog). The script only detects it and waits for a person. Keep it that way.
- **Don't delete or move `chrome_profile/`**: it holds the login. Only one Chrome can use it at a time, so don't start a test while the user's script is running.

## How the page works

- **Pack screen:** an "Ouvrir" button, and a box containing "N / 10", "paquets disponibles" and "Prochain dans m:ss". The countdown is hidden when the counter is full.
- **Reveal screen:** shows "Carte i / 5", a row of empty dot buttons between ‹ and › arrow buttons, and a disabled "Encore N cartes" button. After the last card, that button becomes "Continuer", which returns to the pack screen.
- **Human check:** sometimes appears after "Ouvrir" is clicked. The pack isn't spent until it passes. It was seen in headless mode; it hasn't been seen with a visible browser.
- **Selectors:** elements are found by visible text from JS snippets in `page.py`. CSS classes are Tailwind utilities and aren't stable. When the site changes, update `page.py` only.
