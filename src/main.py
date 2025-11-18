"""Main CLI application for YouTube Data Scraper."""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, IntPrompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeRemainingColumn
from rich.table import Table

try:
    from .api_client import YouTubeAPIClient
    from .config import get_api_key
    from .database import VideoDatabase
    from .quota_tracker import QuotaTracker
    from .banner import BANNER, SHORT_BANNER
    from . import __version__
except ImportError:
    from api_client import YouTubeAPIClient
    from config import get_api_key
    from database import VideoDatabase
    from quota_tracker import QuotaTracker
    from banner import BANNER, SHORT_BANNER
    try:
        from __init__ import __version__
    except:
        __version__ = "1.0.0"

app = typer.Typer(
    help="YouTube Data Scraper - Fetch video metadata using search queries",
    add_completion=False,
    rich_markup_mode="rich"
)
console = Console()


@app.command()
def search(
    query: Optional[str] = typer.Argument(None, help="Search query string (prompted if not provided)"),
    max_results: Optional[int] = typer.Option(None, "--max", "-n", help="Maximum number of results to fetch"),
    output_file: Optional[str] = typer.Option(None, "--output", "-o", help="Custom output JSON filename"),
    no_db: Optional[bool] = typer.Option(None, "--no-db", help="Skip saving to database"),
    interactive: bool = typer.Option(True, "--interactive/--no-interactive", help="Enable/disable interactive mode")
):
    """Search YouTube and fetch video metadata interactively.

    If arguments are not provided, you'll be prompted for them.

    Example:
        ytsora search "How to get good at coding" --max 10
        ytsora search  # Interactive mode
    """
    try:
        if interactive:
            console.print(f"[bold cyan]{BANNER}[/bold cyan]")
            
            if not query:
                query = Prompt.ask(
                    "[bold yellow]Enter search query[/bold yellow]",
                    default=""
                ).strip()
                if not query:
                    console.print("[bold red]Error:[/bold red] Search query cannot be empty!")
                    raise typer.Exit(1)
            
            if max_results is None:
                max_results = IntPrompt.ask(
                    "[bold yellow]How many results to fetch?[/bold yellow]",
                    default=1
                )
                if max_results < 1:
                    console.print("[bold red]Error:[/bold red] Must fetch at least 1 result!")
                    raise typer.Exit(1)
            
            if output_file is None:
                safe_query = "".join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in query)
                safe_query = safe_query.replace(' ', '_')[:50]
                default_filename = f"{safe_query}.json"
                output_file = Prompt.ask(
                    "[bold yellow]Output filename[/bold yellow]",
                    default=default_filename
                )
            
            if no_db is None:
                save_to_db = Confirm.ask(
                    "[bold yellow]Save to database?[/bold yellow]",
                    default=True
                )
                no_db = not save_to_db
            
            console.print("\n[bold]Configuration:[/bold]")
            console.print(f"  [cyan]Query:[/cyan] {query}")
            console.print(f"  [cyan]Results:[/cyan] {max_results}")
            console.print(f"  [cyan]Output:[/cyan] {output_file}")
            console.print(f"  [cyan]Database:[/cyan] {'No' if no_db else 'Yes'}")
            
            proceed = Confirm.ask("\n[bold green]Proceed with search?[/bold green]", default=True)
            if not proceed:
                console.print("[yellow]Search cancelled.[/yellow]")
                raise typer.Exit(0)
        
        if max_results is None:
            max_results = 1
        if no_db is None:
            no_db = False
        if output_file is None:
            safe_query = "".join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in query)
            safe_query = safe_query.replace(' ', '_')[:50]
            output_file = f"{safe_query}.json"
        
        if not interactive:
            console.print("[bold cyan]===============================================================[/bold cyan]")
            console.print("[bold cyan]  ytsora v{} | https://github.com/shaniidev[/bold cyan]".format(__version__))
            console.print("[bold cyan]===============================================================[/bold cyan]")
        
        quota_tracker = QuotaTracker()
        can_perform, needed_quota, remaining_quota = quota_tracker.can_perform_operation(max_results)
        
        console.print(f"\n[bold cyan]Searching YouTube for:[/bold cyan] [yellow]{query}[/yellow]")
        console.print(f"[dim]Fetching top {max_results} result(s)...[/dim]\n")
        
        used_quota = quota_tracker.get_used_quota()
        console.print(Panel(
            f"[bold]API Quota Status[/bold]\n\n"
            f"Used today: [yellow]{used_quota:,}[/yellow] / [cyan]{quota_tracker.DAILY_QUOTA_LIMIT:,}[/cyan]\n"
            f"Remaining: [green]{remaining_quota:,}[/green]\n"
            f"This operation will use: [yellow]{needed_quota:,}[/yellow] units",
            title="📊 Quota",
            border_style="cyan"
        ))
        
        if not can_perform:
            console.print(f"\n[bold red]❌ Error:[/bold red] Not enough quota!")
            console.print(f"Needed: {needed_quota:,} units, Available: {remaining_quota:,} units")
            raise typer.Exit(1)
        
        proceed_quota = Confirm.ask("\n[bold yellow]Proceed with this operation?[/bold yellow]", default=True)
        if not proceed_quota:
            console.print("[yellow]Operation cancelled.[/yellow]")
            raise typer.Exit(0)

        api_key = get_api_key()
        client = YouTubeAPIClient(api_key)
        Path("data").mkdir(exist_ok=True)

        search_requests = 0
        channel_count = 0

        with Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeRemainingColumn(),
            console=console
        ) as progress:
            search_task = progress.add_task("[cyan]Searching videos...", total=None)
            video_ids, search_requests = client.search_videos(query, max_results)
            progress.update(search_task, completed=True)

            metadata_task = progress.add_task(
                "[green]Fetching video metadata...",
                total=len(video_ids)
            )
            videos = client.get_video_metadata(video_ids)

            channel_ids = [v.get('channel_id') for v in videos if v.get('channel_id')]
            channel_count = len(channel_ids)
            if channel_ids:
                progress.update(metadata_task, description="[magenta]Fetching channel data...")
                subscribers = client.get_channel_subscribers(channel_ids)

                for video in videos:
                    channel_id = video.get('channel_id')
                    if channel_id in subscribers:
                        video['user_engagement']['subscribers'] = subscribers[channel_id]

            progress.update(metadata_task, completed=True)
        
        quota_tracker.record_usage(
            search_count=search_requests,
            video_count=len(videos),
            channel_count=channel_count,
            description=f"Search: {query[:50]}"
        )
        
        new_remaining = quota_tracker.get_remaining_quota()
        new_used = quota_tracker.get_used_quota()
        console.print(f"\n[bold green]✓[/bold green] Operation completed!")
        console.print(Panel(
            f"[bold]Updated Quota Status[/bold]\n\n"
            f"Used today: [yellow]{new_used:,}[/yellow] / [cyan]{quota_tracker.DAILY_QUOTA_LIMIT:,}[/cyan]\n"
            f"Remaining: [green]{new_remaining:,}[/green]\n"
            f"Quota used this operation: [yellow]{needed_quota:,}[/yellow] units",
            title="📊 Quota",
            border_style="green"
        ))

        json_path = Path("data") / output_file

        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(videos, f, indent=2, ensure_ascii=False)

        console.print(f"\n[bold green]✓[/bold green] Saved {len(videos)} video(s) to [cyan]{json_path}[/cyan]")

        if not no_db:
            db = VideoDatabase()
            db.insert_videos(videos)
            console.print(f"[bold green]✓[/bold green] Saved to database: [cyan]data/videos.db[/cyan]")

        table = Table(title="Search Results", show_header=True, header_style="bold magenta")
        table.add_column("Title", style="cyan", no_wrap=False, max_width=50)
        table.add_column("Author", style="yellow")
        table.add_column("Views", justify="right", style="green")
        table.add_column("Duration", justify="right")

        for video in videos[:10]:
            table.add_row(
                video['title'][:50] + ("..." if len(video['title']) > 50 else ""),
                video['author'],
                f"{video['user_engagement']['views']:,}",
                video['video_length']
            )

        console.print("\n")
        console.print(table)

        console.print(f"\n[bold]Total results:[/bold] {len(videos)}")
        console.print(f"[bold]Output file:[/bold] {json_path}")

    except FileNotFoundError as e:
        console.print(f"[bold red]Error:[/bold red] {e}", style="red")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}", style="red")
        raise typer.Exit(1)


@app.command()
def version():
    """Show application version and information."""
    console.print("[bold cyan]ytsora v{}[/bold cyan]".format(__version__))
    console.print("[dim]https://github.com/shaniidev[/dim]\n")
    
    console.print("[bold]Version:[/bold] [cyan]{}[/cyan]".format(__version__))
    console.print("[bold]Author:[/bold] [cyan]shaniidev[/cyan]")
    console.print("[bold]GitHub:[/bold] [link=https://github.com/shaniidev]https://github.com/shaniidev[/link]")
    console.print("\n[bold]Available Commands:[/bold]")
    console.print("  [cyan]search[/cyan]    - Search YouTube and fetch video metadata")
    console.print("  [cyan]quota[/cyan]     - Show current API quota status")
    console.print("  [cyan]list-db[/cyan]   - List all videos in database")
    console.print("  [cyan]version[/cyan]    - Show version information")
    console.print("  [cyan]--help[/cyan]    - Show help for any command")
    console.print("\n[dim]Use 'ytsora.py <command> --help' for detailed help[/dim]")


@app.command()
def quota():
    """Show current API quota status."""
    try:
        console.print("[bold cyan]===============================================================[/bold cyan]")
        console.print("[bold cyan]  ytsora v{} | https://github.com/shaniidev[/bold cyan]".format(__version__))
        console.print("[bold cyan]===============================================================[/bold cyan]")
        
        quota_tracker = QuotaTracker()
        used = quota_tracker.get_used_quota()
        remaining = quota_tracker.get_remaining_quota()
        
        console.print("\n[bold]API Quota Status[/bold]\n")
        console.print(Panel(
            f"Used today: [yellow]{used:,}[/yellow] / [cyan]{quota_tracker.DAILY_QUOTA_LIMIT:,}[/cyan]\n"
            f"Remaining: [green]{remaining:,}[/green]\n"
            f"Percentage used: [yellow]{(used / quota_tracker.DAILY_QUOTA_LIMIT * 100):.1f}%[/yellow]",
            title="📊 Quota",
            border_style="cyan"
        ))
        
        data = quota_tracker._load_quota()
        history = data.get("history", [])
        if history:
            console.print("\n[bold]Recent Operations:[/bold]\n")
            table = Table(show_header=True, header_style="bold magenta")
            table.add_column("Time", style="dim")
            table.add_column("Description", style="cyan")
            table.add_column("Quota Used", justify="right", style="yellow")
            
            for entry in history[-10:]:
                timestamp = entry.get("timestamp", "")
                if timestamp:
                    try:
                        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                        time_str = dt.strftime("%H:%M:%S")
                    except:
                        time_str = timestamp[:8] if len(timestamp) > 8 else timestamp
                else:
                    time_str = "Unknown"
                
                table.add_row(
                    time_str,
                    entry.get("description", "N/A")[:40],
                    f"{entry.get('quota_used', 0):,}"
                )
            
            console.print(table)
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}", style="red")
        raise typer.Exit(1)


@app.command()
def list_db():
    """List all videos stored in the database."""
    try:
        console.print("[bold cyan]===============================================================[/bold cyan]")
        console.print("[bold cyan]  ytsora v{} | https://github.com/shaniidev[/bold cyan]".format(__version__))
        console.print("[bold cyan]===============================================================[/bold cyan]")
        
        db = VideoDatabase()
        videos = db.get_all_videos()

        if not videos:
            console.print("[yellow]No videos found in database.[/yellow]")
            return

        table = Table(title=f"Database: {len(videos)} videos", show_header=True, header_style="bold magenta")
        table.add_column("Title", style="cyan", no_wrap=False, max_width=40)
        table.add_column("Author", style="yellow")
        table.add_column("Views", justify="right", style="green")
        table.add_column("Date", style="dim")

        for video in videos[:20]:
            table.add_row(
                video['title'][:40] + ("..." if len(video['title']) > 40 else ""),
                video['author'],
                f"{video['views']:,}",
                video['publication_date']
            )

        console.print("\n")
        console.print(table)

        if len(videos) > 20:
            console.print(f"\n[dim]Showing 20 of {len(videos)} videos. Use --help for more options.[/dim]")

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}", style="red")
        raise typer.Exit(1)


def main():
    """Entry point for the CLI application."""
    app()


if __name__ == "__main__":
    main()

