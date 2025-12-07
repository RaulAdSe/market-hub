"""Command-line interface for Market Hub."""

import asyncio

import typer
from rich.console import Console
from rich.table import Table

from src.browser.manager import browser_manager
from src.connectors.vinted import VintedConnector
from src.connectors.wallapop import WallapopConnector

app = typer.Typer(help="Market Hub - Unified Vinted & Wallapop CLI")
console = Console()

PLATFORMS = ["vinted", "wallapop"]


def get_connector(platform: str):
    """Get the connector for a platform."""
    if platform == "vinted":
        return VintedConnector(browser_manager)
    elif platform == "wallapop":
        return WallapopConnector(browser_manager)
    else:
        raise ValueError(f"Unknown platform: {platform}")


async def _login(platform: str):
    """Async login helper."""
    await browser_manager.start()
    try:
        console.print(f"[yellow]Opening browser for {platform} login...[/yellow]")
        success = await browser_manager.login(platform)
        if success:
            console.print(f"[green]Successfully logged in to {platform}![/green]")
        else:
            console.print(f"[red]Login to {platform} failed.[/red]")
    finally:
        await browser_manager.stop()


async def _status():
    """Async status helper."""
    table = Table(title="Login Status")
    table.add_column("Platform", style="cyan")
    table.add_column("Status", style="green")

    for platform in PLATFORMS:
        has_session = browser_manager.has_session(platform)
        status = "[green]Logged in[/green]" if has_session else "[red]Not logged in[/red]"
        table.add_row(platform.capitalize(), status)

    console.print(table)


async def _search(query: str, platform: str | None, max_price: float | None):
    """Async search helper."""
    await browser_manager.start()
    try:
        platforms_to_search = [platform] if platform else PLATFORMS

        all_results = []
        for p in platforms_to_search:
            if not browser_manager.has_session(p):
                console.print(f"[yellow]Skipping {p} (not logged in)[/yellow]")
                continue

            connector = get_connector(p)
            filters = {}
            if max_price:
                filters["max_price"] = max_price

            console.print(f"[cyan]Searching {p}...[/cyan]")
            results = await connector.search(query, **filters)
            all_results.extend(results)

        if not all_results:
            console.print("[yellow]No results found.[/yellow]")
            return

        table = Table(title=f"Search Results for '{query}'")
        table.add_column("Platform", style="cyan")
        table.add_column("Title", style="white")
        table.add_column("Price", style="green")
        table.add_column("URL", style="dim")

        for item in all_results:
            table.add_row(
                item.platform.capitalize(),
                item.title[:40] + "..." if len(item.title) > 40 else item.title,
                f"{item.price:.2f} {item.currency}",
                item.item_url[:50] + "..." if len(item.item_url) > 50 else item.item_url,
            )

        console.print(table)

    finally:
        await browser_manager.stop()


async def _inbox(platform: str | None):
    """Async inbox helper."""
    await browser_manager.start()
    try:
        platforms_to_check = [platform] if platform else PLATFORMS

        all_conversations = []
        for p in platforms_to_check:
            if not browser_manager.has_session(p):
                console.print(f"[yellow]Skipping {p} (not logged in)[/yellow]")
                continue

            connector = get_connector(p)
            console.print(f"[cyan]Fetching inbox from {p}...[/cyan]")
            conversations = await connector.get_inbox()
            all_conversations.extend(conversations)

        if not all_conversations:
            console.print("[yellow]No conversations found.[/yellow]")
            return

        table = Table(title="Inbox")
        table.add_column("Platform", style="cyan")
        table.add_column("User", style="white")
        table.add_column("Preview", style="dim")
        table.add_column("Unread", style="yellow")
        table.add_column("ID", style="dim")

        for conv in all_conversations:
            unread_mark = "[bold yellow]*[/bold yellow]" if conv.unread else ""
            preview = conv.last_message_preview or ""
            preview = preview[:30] + "..." if len(preview) > 30 else preview

            table.add_row(
                conv.platform.capitalize(),
                conv.other_user_name,
                preview,
                unread_mark,
                conv.external_id[:8] + "..." if len(conv.external_id) > 8 else conv.external_id,
            )

        console.print(table)

    finally:
        await browser_manager.stop()


async def _listings(platform: str | None):
    """Async listings helper."""
    await browser_manager.start()
    try:
        platforms_to_check = [platform] if platform else PLATFORMS

        all_listings = []
        for p in platforms_to_check:
            if not browser_manager.has_session(p):
                console.print(f"[yellow]Skipping {p} (not logged in)[/yellow]")
                continue

            connector = get_connector(p)
            console.print(f"[cyan]Fetching listings from {p}...[/cyan]")
            listings = await connector.get_my_listings()
            all_listings.extend(listings)

        if not all_listings:
            console.print("[yellow]No listings found.[/yellow]")
            return

        table = Table(title="My Listings")
        table.add_column("Platform", style="cyan")
        table.add_column("Title", style="white")
        table.add_column("Price", style="green")
        table.add_column("Status", style="yellow")

        for listing in all_listings:
            table.add_row(
                listing.platform.capitalize(),
                listing.title[:40] + "..." if len(listing.title) > 40 else listing.title,
                f"{listing.price:.2f} {listing.currency}",
                listing.status,
            )

        console.print(table)

    finally:
        await browser_manager.stop()


# CLI Commands


@app.command()
def login(platform: str = typer.Argument(..., help="Platform to login to (vinted or wallapop)")):
    """Login to a platform via Google OAuth."""
    if platform not in PLATFORMS:
        console.print(f"[red]Unknown platform: {platform}. Use 'vinted' or 'wallapop'.[/red]")
        raise typer.Exit(1)

    asyncio.run(_login(platform))


@app.command()
def status():
    """Check login status for all platforms."""
    asyncio.run(_status())


@app.command()
def search(
    query: str = typer.Argument(..., help="Search query"),
    platform: str = typer.Option(None, "--platform", "-p", help="Limit to specific platform"),
    max_price: float = typer.Option(None, "--max-price", "-m", help="Maximum price filter"),
):
    """Search for items across platforms."""
    if platform and platform not in PLATFORMS:
        console.print(f"[red]Unknown platform: {platform}[/red]")
        raise typer.Exit(1)

    asyncio.run(_search(query, platform, max_price))


@app.command()
def inbox(
    platform: str = typer.Option(None, "--platform", "-p", help="Limit to specific platform"),
):
    """View inbox conversations."""
    if platform and platform not in PLATFORMS:
        console.print(f"[red]Unknown platform: {platform}[/red]")
        raise typer.Exit(1)

    asyncio.run(_inbox(platform))


@app.command()
def listings(
    platform: str = typer.Option(None, "--platform", "-p", help="Limit to specific platform"),
):
    """View your active listings."""
    if platform and platform not in PLATFORMS:
        console.print(f"[red]Unknown platform: {platform}[/red]")
        raise typer.Exit(1)

    asyncio.run(_listings(platform))


if __name__ == "__main__":
    app()
