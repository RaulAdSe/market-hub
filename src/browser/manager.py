"""Browser manager for Playwright automation."""

import asyncio
import random
from pathlib import Path

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from src.config import settings


class AuthRequired(Exception):
    """Raised when authentication is required but no session exists."""

    pass


class BrowserManager:
    """Manages Playwright browser instances and sessions."""

    def __init__(self):
        self._playwright = None
        self._browser: Browser | None = None
        self._contexts: dict[str, BrowserContext] = {}

    async def start(self):
        """Start the Playwright browser instance."""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=settings.headless,
            slow_mo=settings.slow_mo,
        )

    async def stop(self):
        """Stop the browser and clean up."""
        for context in self._contexts.values():
            await context.close()
        self._contexts.clear()

        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    def _session_path(self, platform: str) -> Path:
        """Get the session file path for a platform."""
        return settings.sessions_dir / f"{platform}_session.json"

    def has_session(self, platform: str) -> bool:
        """Check if a session file exists for the platform."""
        return self._session_path(platform).exists()

    async def get_context(self, platform: str) -> BrowserContext:
        """Get or create a browser context for a platform."""
        if platform in self._contexts:
            return self._contexts[platform]

        session_path = self._session_path(platform)
        if not session_path.exists():
            raise AuthRequired(f"No session for {platform}. Please login first.")

        context = await self._browser.new_context(storage_state=str(session_path))
        self._contexts[platform] = context
        return context

    async def get_page(self, platform: str) -> Page:
        """Get a new page for the platform."""
        context = await self.get_context(platform)
        return await context.new_page()

    async def login(self, platform: str) -> bool:
        """
        Launch a visible browser for OAuth login.

        The user must complete the login manually. Once logged in,
        the session is saved for future headless use.
        """
        # Use a separate visible browser for login
        browser = await self._playwright.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        try:
            if platform == "vinted":
                await self._login_vinted(page)
            elif platform == "wallapop":
                await self._login_wallapop(page)
            else:
                raise ValueError(f"Unknown platform: {platform}")

            # Save session
            session_path = self._session_path(platform)
            await context.storage_state(path=str(session_path))

            # Clear cached context so it reloads with new session
            if platform in self._contexts:
                await self._contexts[platform].close()
                del self._contexts[platform]

            return True

        finally:
            await browser.close()

    async def _login_vinted(self, page: Page):
        """Handle Vinted login flow."""
        await page.goto(f"{settings.vinted_base_url}/member/login")

        # Wait for user to complete login (detect redirect to member area or home)
        print("Please complete the login in the browser window...")
        print("Waiting for login to complete...")

        # Wait until URL changes to indicate successful login
        await page.wait_for_url(
            lambda url: "/member/login" not in url and "vinted" in url,
            timeout=300000,  # 5 minutes
        )

        print("Login successful!")

    async def _login_wallapop(self, page: Page):
        """Handle Wallapop login flow."""
        await page.goto(f"{settings.wallapop_base_url}/login")

        print("Please complete the login in the browser window...")
        print("Waiting for login to complete...")

        # Wait until URL changes to indicate successful login
        await page.wait_for_url(
            lambda url: "/login" not in url and "wallapop" in url,
            timeout=300000,  # 5 minutes
        )

        print("Login successful!")

    async def invalidate_session(self, platform: str):
        """Remove a session (logout)."""
        # Close context if open
        if platform in self._contexts:
            await self._contexts[platform].close()
            del self._contexts[platform]

        # Delete session file
        session_path = self._session_path(platform)
        if session_path.exists():
            session_path.unlink()


async def human_delay():
    """Add a random human-like delay between actions."""
    delay = random.uniform(settings.min_delay, settings.max_delay)
    await asyncio.sleep(delay)


# Global singleton instance
browser_manager = BrowserManager()
