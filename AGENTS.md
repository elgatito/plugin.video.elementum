# Repository Guidelines

## Project Structure & Module Organization
This repository is a Kodi add-on package. Top-level entry points are `navigation.py` and `service.py`. Core Python code lives in `resources/site-packages/elementum/` (add-on logic) and `resources/site-packages/bjsonrpc/` (RPC support).
Web UI source is the browser build of the TV app, https://github.com/ElementumOrg/elementum-tv; its compiled output is committed under `resources/web/` (`ref.txt` is the source commit).
UI assets, skins, and localization files are under `resources/img/`, `resources/skins/`, and `resources/language/<Language>/strings.po`.
Release/build tooling is at the root: `Makefile`, `bundle.sh`, `release.sh`, and translation scripts in `scripts/`.

## Build, Test, and Development Commands
- `pip install -r requirements.txt`: install Python tooling (`flake8`).
- `flake8`: run Python lint checks (configured in `setup.cfg`).
- `./scripts/xgettext.sh`: validate/update translation catalogs.
- `make`: clean and build the main distributable zip.
- `make locales`: merge `resources/language/messages.pot` into each locale file.
- `make zipfiles`: build per-platform zip artifacts.
- `./bundle.sh --binaries=/path/to/elementum/build`: package add-on using prebuilt daemon binaries.
- `npm run dev:web` in the elementum-tv checkout: run Web UI locally (Node.js 24).
- `make web`: type check and build Web UI from the elementum-tv checkout next to this repository (or `WEB_SRC=<path>`) into `resources/web/`. Commit the elementum-tv changes and push them first: CI rebuilds the commit in `ref.txt` and fails if the result differs.

## Coding Style & Naming Conventions
Use 4-space indentation for Python. Prefer `snake_case` for Python files, functions, and variables; keep module names lowercase.
Run `flake8` before committing; project lint rules allow selected exceptions and a high line limit (`max-line-length = 370`).
For Web UI, follow existing TypeScript + React conventions, ESLint (`typescript-eslint` + `react-hooks`), and Prettier (`singleQuote: true`, `trailingComma: all`, width 140).

## Testing Guidelines
CI primarily enforces lint and localization integrity (`flake8` and `./scripts/xgettext.sh`), packaging (`make`), and an up-to-date `resources/web/` build.
After editing `resources/settings.xml`, run `python3 scripts/check_settings.py`: conditions like `eq(-N,value)` are relative, count every `<setting>` element including separators, and break silently when settings are added or reordered.
There is no large in-repo Python unit test suite today; if you add tests, use `pytest` conventions (`test_*.py`) and keep tests outside vendored code.
For UI changes, change elementum-tv, run `make web` and include manual verification notes.

## Commit & Pull Request Guidelines
Use focused, imperative commit messages; optional scope prefixes and issue refs are common (example: `proxy: fix no_proxy handling (#1143)`).
Avoid mixing unrelated changes (translations, refactors, behavior fixes) in one commit.
Open PRs against `master` and complete the template: description, related issue, motivation, testing, and change type. Include screenshots for UI changes.

## Security & Configuration Tips
Do not commit secrets, tokens, or machine-specific paths. Keep release credentials in environment variables only.

## Localizations Guidelines
Always add translations for all languages for new localizations.