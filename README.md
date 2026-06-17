# AnideckCLI

A command-line tool for browsing anime series, seasons, and episodes. It uses Playwright to navigate a streaming site, extracts structured data, and displays everything in a formatted terminal interface.

![Demo](assets/demo.gif)
## Why this project

I built this to understand how headless browsers work in practice and how to turn unstructured HTML into structured data. The code handles search, pagination of results, extraction of seasons and episodes from dynamically rendered pages, and session caching to avoid redundant requests. The scraping logic is separated from the CLI layer so it could later be reused as part of a larger application.

The play command is not implemented in this version. The tool focuses on browsing and discovery - finding a series, picking a season, and listing episodes. The data extraction logic was later used as the backend for a React-based project called ANIDECK.

## Features

- Search for anime by name, with results displayed in a formatted table
- Load an anime directly by URL
- List all seasons of a loaded anime with episode counts
- List episodes within a selected season
- Session-based caching for seasons and episodes
- Externalized configuration through a .env file

## Tech stack

- Python 3.10+
- Playwright - browser automation
- Rich - terminal output formatting
- python-dotenv - environment variable loading

## Setup

```bash
git clone https://github.com/Lennardsmw/AniDeckCLI.git
cd anideck-cli

python -m venv .venv
source .venv/bin/activate
# or on Windows: .venv\Scripts\activate

pip install -r requirements.txt
playwright install chromium

cp .env.example .env
# Edit .env and set PROVIDER_BASE_URL to your streaming site
```

## Usage

```bash
python main.py
```

Once running, use the interactive prompt:

```
anideck> help

Available commands:
  load <url>             - Load anime from URL
  search <name>          - Search and load anime
  seasons                - List available seasons
  episodes <num>         - List episodes of a season
  play <season>:<ep>     - Play an episode
  help                   - Show this help
  quit                   - Exit
```

Example workflow:

```
anideck> search one piece
  -> Displays search results in a table
  -> Select an entry by number
  -> Anime is loaded, seasons are extracted

anideck> seasons
  -> Shows all seasons with episode counts

anideck> episodes 1
  -> Lists all episodes of season 1
```

## Project structure

```
anideck-cli/
  main.py          Entry point and CLI event loop
  test_main.py     Unit tests
  requirements.txt Python dependencies
  .env.example     Environment variable template
  README.md        This file
```

## Limitations

- Play functionality is not included. This tool was designed as a data browser. The scraping core was later integrated into a separate project with video playback.
- The tool requires a browser window to open (Playwright runs in non-headless mode) because the target site relies on JavaScript rendering.
- The provider URL is loaded from a .env file. Without it, the tool has no target to scrape.

## What I learned

- How headless browser automation works in practice
- Extracting data from pages that rely on JavaScript rendering
- Designing an interactive CLI with command parsing and state management
- Structuring a project so that scraping logic is independent of the user interface
- Session-scoped caching to avoid redundant network calls

## License

MIT
