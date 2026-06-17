import logging
import os

from dotenv import load_dotenv
from playwright.sync_api import TimeoutError, sync_playwright
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

load_dotenv()

logging.basicConfig(
    level=logging.WARNING, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

console = Console()

PROVIDER_BASE_URL = os.getenv("PROVIDER_BASE_URL", "")
SHOW_LINKS = os.getenv("SHOW_LINKS", "false").lower() in ("true", "1", "yes")


class AnideckCLI:
    def __init__(self):
        self.browser = None
        self.page = None
        self.playwright = None
        self.current_anime_url = None
        self.current_anime_title = None
        self.seasons = []
        self.episodes = {}

    def clear_screen(self):
        os.system("cls" if os.name == "nt" else "clear")

    def get_full_url(self, path: str) -> str:
        if path.startswith("http"):
            return path
        return f"{PROVIDER_BASE_URL}{path}"

    def init_browser(self):
        if not self.playwright:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(headless=True)
            self.page = self.browser.new_page()

    def close_browser(self):
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()

    def load_anime(self, url: str) -> bool:

        try:
            self.init_browser()
            self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
            self.page.wait_for_timeout(3000)

            try:
                consent_button = self.page.locator("button").filter(
                    has_text="Akzeptieren"
                )
                if consent_button.count() > 0:
                    consent_button.first.click(timeout=5000)
                    self.page.wait_for_timeout(2000)
            except:
                pass

            anime_title_elem = self.page.locator("h1[itemprop='name'] span")
            self.current_anime_title = (
                anime_title_elem.text_content().strip()
                if anime_title_elem.count() > 0
                else "Unknown Anime"
            )
            self.current_anime_url = url

            console.print(
                Panel(f"[bold green]Loaded: {self.current_anime_title}[/bold green]")
            )
            return True

        except Exception as e:
            console.print(f"[red]Error loading anime: {e}[/red]")
            return False

    def cmd_load(self, url):
        self.load_anime(url)

    def is_main_anime_url(self, url: str) -> bool:
        if url.startswith(PROVIDER_BASE_URL):
            path = url[len(PROVIDER_BASE_URL) :]
        else:
            path = url
        if not path.startswith("/anime/stream/"):
            return False

        remaining_path = path[14:]

        path_segments = remaining_path.split("/")

        if len(path_segments) == 1 and path_segments[0]:
            return True

        if len(path_segments) > 1:
            for segment in path_segments[1:]:
                if "staffel" in segment.lower() or segment.isdigit():
                    return False

        return True

    def search_anime_results(self, name):
        try:
            self.init_browser()
            console.print(f"[blue]Searching for: {name}[/blue]")

            self.page.goto(
                f"{PROVIDER_BASE_URL}/search",
                wait_until="domcontentloaded",
                timeout=60000,
            )

            try:
                consent_button = self.page.locator("button").filter(
                    has_text="Akzeptieren"
                )
                if consent_button.count() > 0:
                    consent_button.first.click(timeout=5000)
                    self.page.wait_for_timeout(2000)
            except:
                pass

            self.page.wait_for_selector("#search", timeout=10000)
            self.page.fill("#search", name)

            try:
                self.page.wait_for_selector("#searchResults li", timeout=15000)
                self.page.wait_for_timeout(200)
            except TimeoutError:
                console.print(
                    "[yellow]No search results found or timeout occurred[/yellow]"
                )
                return []
            anime_data = self.page.evaluate("""
                () => {
                    const results = [];
                    const listItems = document.querySelectorAll('#searchResults li');

                    listItems.forEach(item => {
                        const link = item.querySelector('a');
                        if (link) {
                            const href = link.getAttribute('href');
                            const titleElement = link.querySelector('strong');
                            const title = titleElement ? titleElement.textContent.trim() : '';

                            if (href && href.includes('anime/stream/') && title) {
                                const fullUrl = href.startsWith('http') ? href : window.location.origin + href;
                                results.push({
                                    name: title,
                                    link: fullUrl
                                });
                            }
                        }
                    });

                    return results;
                }
            """)
            filtered_results = []
            for anime in anime_data:
                if self.is_main_anime_url(anime["link"]):
                    filtered_results.append(anime)

            return filtered_results
        except Exception as e:
            console.print(f"[red]Error searching for anime: {e}[/red]")
            return []

    def search_by_name(self, name: str) -> bool:
        results = self.search_anime_results(name)
        if not results:
            console.print(f"[red]No anime found for '{name}'[/red]")
            return False

        if len(results) == 1:
            console.print("[green]Found 1 series, loading automatically...[/green]")
            return self.load_anime(results[0]["link"])

        table = Table(title=f"Main Anime Search Results for '{name}' ")
        table.add_column("No.", style="cyan", no_wrap=True)
        table.add_column("Anime Title", style="green")

        if SHOW_LINKS:
            table.add_column("URL", style="blue", max_width=50)

        for i, anime in enumerate(results, 1):
            if SHOW_LINKS:
                display_url = anime["link"]
                if len(display_url) > 50:
                    display_url = display_url[:47] + "..."
                table.add_row(str(i), anime["name"], display_url)
            else:
                table.add_row(str(i), anime["name"])
        console.print(table)

        try:
            while True:
                choice = (
                    Prompt.ask(
                        f"[cyan]Select anime (1-{len(results)}) or 'c' to cancel[/cyan]"
                    )
                    .strip()
                    .lower()
                )

                if choice == "c" or choice == "cancel":
                    console.print("[yellow]Search cancelled[/yellow]")
                    return False

                try:
                    choice_num = int(choice)
                    if 1 <= choice_num <= len(results):
                        selected_anime = results[choice_num - 1]
                        console.print(
                            f"[green]Loading: {selected_anime['name']}[/green]"
                        )
                        return self.load_anime(selected_anime["link"])
                    else:
                        console.print(
                            f"[red]Please enter a number between 1 and {len(results)}[/red]"
                        )
                except ValueError:
                    console.print(
                        "[red]Please enter a valid number or 'c' to cancel[/red]"
                    )

        except KeyboardInterrupt:
            console.print("\n[yellow]Search cancelled[/yellow]")
            return False

    def cmd_list_seasons(self):
        if not self.current_anime_title:
            console.print(
                "[red]No anime loaded. Use 'load <url>' or 'search <name>' first.[/red]"
            )
            return
        if not self.seasons:
            console.print("[yellow]No seasons found or not extracted yet.[/yellow]")
            return

        table = Table(title=f"Seasons for {self.current_anime_title}")
        table.add_column("Season", style="cyan")

        for season in self.seasons:
            num = season.get("number", "?")
            table.add_row(str(num))

        console.print(table)

    def extract_seasons(self):
        results = []
        try:
            nav_div = self.page.locator("div.hosterSiteDirectNav")
            if nav_div.count() > 0:
                uls = nav_div.locator("ul")

                if uls.count() > 0:
                    all_links = uls.first.locator("a").all()
                    for link in all_links:
                        href = link.get_attribute("href") or ""
                        title = link.get_attribute("title") or ""

                        if "/episode-" in href:
                            continue

                        if "/staffel-" in href or "/filme" in href:
                            number = None
                            if "/staffel-" in href:
                                try:
                                    number = int(
                                        href.split("/staffel-")[1].split("/")[0]
                                    )
                                except:
                                    pass
                            results.append(
                                {
                                    "number": number or title.strip(),
                                    "title": title.strip(),
                                    "url": self.get_full_url(href),
                                }
                            )

        except Exception as e:
            logger.error(f"Error extracting seasons: {e}")

        return results

    def extract_episodes_for_season(self, season_url: str):
        results = []
        try:
            if self.page.url != season_url:
                self.page.goto(season_url, wait_until="domcontentloaded")
                self.page.wait_for_timeout(2000)

            episode_rows = self.page.locator("table.seasonEpisodesList tbody tr").all()
            for row in episode_rows:
                link = row.locator("td.seasonEpisodeTitle a").first
                if link.count() > 0:
                    href = link.get_attribute("href") or ""
                    strong = link.locator("strong").first
                    title = (
                        strong.text_content().strip()
                        if strong.count() > 0
                        else link.text_content().strip()
                    )
                    results.append(
                        {
                            "title": title,
                            "url": self.get_full_url(href),
                        }
                    )
        except Exception as e:
            logger.error(f"Error extracting episodes: {e}")

        return results

    def cmd_list_episodes(self, season_num: str):
        try:
            season_idx = int(season_num) - 1
            if season_idx < 0 or season_idx >= len(self.seasons):
                console.print(
                    f"[red]Invalid season number. Available: 1-{len(self.seasons)}[/red]"
                )
                return

            season = self.seasons[season_idx]

            if season_num not in self.episodes:
                console.print(
                    f"[blue]Loading episodes for season {season_num}...[/blue]"
                )
                self.episodes[season_num] = self.extract_episodes_for_season(
                    season["url"]
                )

            episodes = self.episodes[season_num]

            table = Table(title=f"Episodes for Season {season_num}")
            table.add_column("No.", style="cyan", no_wrap=True)
            table.add_column("Title", style="green")

            if SHOW_LINKS:
                table.add_column("URL", style="blue", max_width=60)

            for i, ep in enumerate(episodes, 1):
                title = ep.get("title") or f"Episode {i}"
                if SHOW_LINKS:
                    display_url = ep["url"]
                    if len(display_url) > 60:
                        display_url = display_url[:57] + "..."
                    table.add_row(str(i), title, display_url)
                else:
                    table.add_row(str(i), title)

            console.print(table)

        except ValueError:
            console.print("[red]Invalid season number.[/red]")

    def cmd_play(self, episode_spec: str):
        console.print(
            "[yellow]Play command not available - this is a data browser only[/yellow]"
        )

    def run_cli(self):
        self.clear_screen()
        console.print(Panel("[bold green]Anideck CLI - Command Interface[/bold green]"))
        console.print("[yellow]Commands:[/yellow]")
        console.print("  [cyan]load <url>[/cyan]             - Load anime from URL")
        console.print("  [cyan]search <name>[/cyan]          - Search and load anime")
        console.print("  [cyan]seasons[/cyan]                - List available seasons")
        console.print(
            "  [cyan]episodes <num>[/cyan]         - List episodes of a season"
        )
        console.print("  [cyan]play <season>:<ep>[/cyan]     - Play an episode")
        console.print("  [cyan]help[/cyan]                   - Show this help")
        console.print("  [cyan]quit[/cyan]                   - Exit")
        console.print()

        try:
            while True:
                command = Prompt.ask("[bold cyan]anideck>[/bold cyan]").strip()

                if not command:
                    continue

                self.clear_screen()

                parts = command.split(None, 1)
                cmd = parts[0].lower()
                args = parts[1] if len(parts) > 1 else ""

                if cmd == "quit" or cmd == "exit":
                    break
                elif cmd == "help":
                    console.print("[yellow]Available commands:[/yellow]")
                    console.print(
                        "  [cyan]load <url>[/cyan]             - Load anime from URL"
                    )
                    console.print(
                        "  [cyan]search <name>[/cyan]          - Search and load anime"
                    )
                    console.print(
                        "  [cyan]seasons[/cyan]                - List available seasons"
                    )
                    console.print(
                        "  [cyan]episodes <num>[/cyan]         - List episodes of a season"
                    )
                    console.print(
                        "  [cyan]play <season>:<ep>[/cyan]     - Play an episode"
                    )
                    console.print(
                        "  [cyan]help[/cyan]                   - Show this help"
                    )
                    console.print("  [cyan]quit[/cyan]                   - Exit")

                elif cmd == "load":
                    if args:
                        if args.startswith("http") or args.startswith("www."):
                            self.cmd_load(args)
                            self.seasons = self.extract_seasons()
                        else:
                            console.print(
                                f"[yellow]'{args}' doesn't look like a URL, searching instead...[/yellow]"
                            )
                            if self.search_by_name(args):
                                self.seasons = self.extract_seasons()
                    else:
                        console.print("[red]Usage: load <url>[/red]")
                elif cmd == "seasons":
                    self.cmd_list_seasons()
                elif cmd == "episodes":
                    if args:
                        self.cmd_list_episodes(args)
                    else:
                        console.print("[red]Usage: episodes <season_number>[/red]")
                elif cmd == "play":
                    if args:
                        self.cmd_play(args)
                    else:
                        console.print(
                            "[red]Usage: play <season>:<episode> (e.g., play 3:1)[/red]"
                        )
                elif cmd == "search":
                    if args:
                        if self.search_by_name(args):
                            self.seasons = self.extract_seasons()
                    else:
                        console.print(
                            "[red]Usage: search <title> (e.g., search Dragon Ball)[/red]"
                        )

                else:
                    console.print(
                        f"[red]Unknown command: {cmd}. Type 'help' for available commands.[/red]"
                    )

        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted by user[/yellow]")
        finally:
            self.close_browser()
            console.print("[green]Goodbye![/green]")


if __name__ == "__main__":
    cli = AnideckCLI()
    cli.run_cli()
