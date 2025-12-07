"""Base connector interface for marketplace platforms."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from playwright.async_api import Page

from src.browser.manager import BrowserManager, human_delay


@dataclass
class SearchResult:
    """A search result item."""

    platform: str
    external_id: str
    title: str
    price: float
    currency: str
    image_url: str | None
    item_url: str
    seller_name: str | None


@dataclass
class Listing:
    """A user's listing."""

    platform: str
    external_id: str
    title: str
    price: float
    currency: str
    status: str
    image_url: str | None
    item_url: str


@dataclass
class Conversation:
    """A conversation/inbox thread."""

    platform: str
    external_id: str
    other_user_name: str
    other_user_avatar: str | None
    listing_title: str | None
    last_message_preview: str | None
    unread: bool


@dataclass
class Message:
    """A message within a conversation."""

    external_id: str
    sender_name: str
    sender_is_me: bool
    content: str
    timestamp: str | None


class MarketplaceConnector(ABC):
    """Abstract base class for marketplace platform connectors."""

    platform: str = ""
    base_url: str = ""

    def __init__(self, browser_manager: BrowserManager):
        self.browser_manager = browser_manager

    async def get_page(self) -> Page:
        """Get a new browser page for this platform."""
        return await self.browser_manager.get_page(self.platform)

    async def _delay(self):
        """Add a human-like delay."""
        await human_delay()

    @abstractmethod
    async def search(self, query: str, **filters) -> list[SearchResult]:
        """Search for items on the platform."""
        pass

    @abstractmethod
    async def get_my_listings(self) -> list[Listing]:
        """Get the user's active listings."""
        pass

    @abstractmethod
    async def get_inbox(self) -> list[Conversation]:
        """Get the user's conversations."""
        pass

    @abstractmethod
    async def get_conversation(self, conversation_id: str) -> list[Message]:
        """Get messages in a conversation."""
        pass

    @abstractmethod
    async def send_message(self, conversation_id: str, text: str) -> bool:
        """Send a message in a conversation."""
        pass
