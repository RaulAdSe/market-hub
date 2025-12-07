# Architecture

## System Overview

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   CLI / Web UI  │ ←→  │  FastAPI Backend │ ←→  │  SQLite / DB    │
│   (dashboard)   │     │  (REST + logic)  │     │                 │
└─────────────────┘     └──────────────────┘     └─────────────────┘
                               ↑
                     ┌─────────┴─────────┐
                     │  Browser Manager  │
                     │   (Playwright)    │
                     └─────────┬─────────┘
                     ┌─────────┴─────────┐
                     │                   │
              ┌──────┴──────┐     ┌──────┴──────┐
              │   Vinted    │     │  Wallapop   │
              │  Connector  │     │  Connector  │
              │ (browser)   │     │ (browser)   │
              └─────────────┘     └─────────────┘
```

## Components

### 1. FastAPI Backend

The central orchestrator that:
- Exposes REST endpoints for the UI
- Coordinates calls to platform connectors
- Manages data persistence
- Triggers browser automation tasks

**Key Modules:**
- `main.py` - FastAPI app entry point
- `routers/` - API route definitions
- `services/` - Business logic
- `connectors/` - Platform adapters (Playwright-based)

### 2. Browser Manager

Manages Playwright browser instances and sessions:

```python
class BrowserManager:
    """Manages browser contexts for all platforms."""

    def __init__(self):
        self.playwright = None
        self.browser = None
        self.contexts: dict[str, BrowserContext] = {}

    async def start(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=True)

    async def get_context(self, platform: str) -> BrowserContext:
        """Get or create a browser context for a platform."""
        if platform not in self.contexts:
            session_path = f"sessions/{platform}_session.json"
            if Path(session_path).exists():
                self.contexts[platform] = await self.browser.new_context(
                    storage_state=session_path
                )
            else:
                raise AuthRequired(f"No session for {platform}")
        return self.contexts[platform]

    async def login(self, platform: str) -> bool:
        """Launch visible browser for OAuth login."""
        browser = await self.playwright.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        # Navigate to login, user completes OAuth manually
        # ...

        await context.storage_state(path=f"sessions/{platform}_session.json")
        await browser.close()
        return True
```

### 3. Platform Connectors

Each connector uses Playwright to interact with the platform UI:

```python
from abc import ABC, abstractmethod
from playwright.async_api import Page

class MarketplaceConnector(ABC):
    def __init__(self, browser_manager: BrowserManager, platform: str):
        self.browser_manager = browser_manager
        self.platform = platform

    async def get_page(self) -> Page:
        context = await self.browser_manager.get_context(self.platform)
        return await context.new_page()

    @abstractmethod
    async def search(self, query: str, filters: dict) -> list[Item]:
        pass

    @abstractmethod
    async def get_my_listings(self) -> list[Listing]:
        pass

    @abstractmethod
    async def get_inbox(self) -> list[Conversation]:
        pass

    @abstractmethod
    async def get_conversation(self, id: str) -> Conversation:
        pass

    @abstractmethod
    async def send_message(self, conversation_id: str, text: str) -> Message:
        pass

    @abstractmethod
    async def create_listing(self, item: ItemCreate) -> Listing:
        pass

    @abstractmethod
    async def delete_listing(self, listing_id: str) -> bool:
        pass
```

#### Vinted Connector

```python
class VintedConnector(MarketplaceConnector):
    BASE_URL = "https://www.vinted.es"  # Configurable per country

    async def search(self, query: str, filters: dict) -> list[Item]:
        page = await self.get_page()
        try:
            await page.goto(f"{self.BASE_URL}/catalog?search_text={query}")
            await page.wait_for_selector('.feed-grid__item')
            # Extract items from DOM...
        finally:
            await page.close()

    async def get_inbox(self) -> list[Conversation]:
        page = await self.get_page()
        try:
            await page.goto(f"{self.BASE_URL}/inbox")
            await page.wait_for_selector('[data-testid="conversation"]')
            # Extract conversations from DOM...
        finally:
            await page.close()
```

#### Wallapop Connector

```python
class WallapopConnector(MarketplaceConnector):
    BASE_URL = "https://es.wallapop.com"

    async def search(self, query: str, filters: dict) -> list[Item]:
        page = await self.get_page()
        try:
            await page.goto(f"{self.BASE_URL}/search?keywords={query}")
            await page.wait_for_load_state('networkidle')
            # Extract items from DOM...
        finally:
            await page.close()
```

### 4. Database Layer

SQLite for local development, PostgreSQL option for production.

**Tables:**
- `platforms` - Platform metadata (vinted, wallapop)
- `sessions` - Session validity tracking
- `listings` - Unified listing records
- `conversations` - Message threads
- `messages` - Individual messages
- `searches` - Saved search queries

### 5. Session Storage

Browser sessions are persisted as JSON files:

```
sessions/
├── vinted_session.json      # Cookies + localStorage
├── wallapop_session.json
└── .gitignore               # Never commit sessions!
```

**Session lifecycle:**
1. User triggers login → visible browser opens
2. User completes Google OAuth manually
3. Session saved to JSON file
4. Subsequent requests use headless browser with saved session
5. If session expires → prompt re-login

### 6. Frontend

**Phase 1: CLI**
- Simple command-line interface
- `login`, `search`, `inbox`, `listings`, `post` commands

**Phase 2: Web UI**
- React or simple server-rendered templates
- Dashboard showing unified inbox + listings
- Search interface

## Data Flow Examples

### Login Flow
```
User → CLI `login vinted` → Backend
    → BrowserManager.login("vinted")
    → Launch visible Chromium
    → Navigate to Vinted login
    → User clicks "Sign in with Google"
    → User completes OAuth in browser
    → Redirect back to Vinted (logged in)
    → Save session to sessions/vinted_session.json
    → Close browser → Return success
```

### Search Flow
```
User → API GET /search?q=iphone → Backend
    → VintedConnector.search("iphone")
        → Get page from BrowserManager
        → Navigate to vinted.es/catalog?search_text=iphone
        → Wait for items to load
        → Extract item data from DOM
        → Close page
    → WallapopConnector.search("iphone") [parallel]
        → Same process for Wallapop
    → Merge results → Return unified list
```

### Send Message Flow
```
User → API POST /inbox/{id}/messages → Backend
    → Identify platform from conversation
    → Connector.send_message(id, text)
        → Get page from BrowserManager
        → Navigate to conversation
        → Find message input
        → Type message
        → Click send
        → Wait for confirmation
        → Close page
    → Save to DB → Return success
```

## Directory Structure

```
second-hand/
├── doc/
│   ├── README.md
│   ├── architecture.md
│   ├── api-research.md
│   ├── data-model.md
│   └── roadmap.md
├── sessions/                    # Git-ignored session storage
│   ├── .gitignore
│   ├── vinted_session.json
│   └── wallapop_session.json
├── src/
│   ├── main.py
│   ├── config.py
│   ├── browser/
│   │   ├── __init__.py
│   │   └── manager.py           # BrowserManager class
│   ├── database/
│   │   ├── __init__.py
│   │   ├── models.py
│   │   └── connection.py
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── search.py
│   │   ├── listings.py
│   │   └── inbox.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── search.py
│   │   ├── listings.py
│   │   └── messaging.py
│   ├── connectors/
│   │   ├── __init__.py
│   │   ├── base.py              # Abstract connector
│   │   ├── vinted.py
│   │   └── wallapop.py
│   └── schemas/
│       ├── __init__.py
│       ├── listing.py
│       ├── conversation.py
│       └── search.py
├── tests/
├── cli.py                       # CLI entry point
├── requirements.txt
├── pyproject.toml
└── .env.example
```

## Concurrency Considerations

- **One browser instance** shared across requests
- **Multiple contexts** (one per platform) for session isolation
- **Page per request** - create page, do work, close page
- **Async throughout** - FastAPI + Playwright async APIs
- **Rate limiting** - Add delays between actions to mimic human behavior

```python
# Example: human-like delays
import asyncio
import random

async def human_delay():
    await asyncio.sleep(random.uniform(0.5, 2.0))
```
