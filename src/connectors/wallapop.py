"""Wallapop platform connector."""

from src.browser.manager import BrowserManager
from src.config import settings
from src.connectors.base import (
    Conversation,
    Listing,
    MarketplaceConnector,
    Message,
    SearchResult,
)


class WallapopConnector(MarketplaceConnector):
    """Connector for Wallapop marketplace."""

    platform = "wallapop"
    base_url = settings.wallapop_base_url

    def __init__(self, browser_manager: BrowserManager):
        super().__init__(browser_manager)

    async def search(self, query: str, **filters) -> list[SearchResult]:
        """Search for items on Wallapop."""
        page = await self.get_page()
        results = []

        try:
            # Build search URL
            url = f"{self.base_url}/search?keywords={query}"
            if "max_price" in filters:
                url += f"&max_sale_price={filters['max_price']}"
            if "min_price" in filters:
                url += f"&min_sale_price={filters['min_price']}"

            await page.goto(url)
            await self._delay()

            # Wallapop is an SPA, wait for network idle
            await page.wait_for_load_state("networkidle")

            # Wait for item cards to appear
            await page.wait_for_selector('[data-testid="item-card"]', timeout=10000)

            items = await page.query_selector_all('[data-testid="item-card"]')

            for item in items[:20]:
                try:
                    title_el = await item.query_selector('[data-testid="item-card-title"]')
                    price_el = await item.query_selector('[data-testid="item-card-price"]')
                    link_el = await item.query_selector("a")
                    img_el = await item.query_selector("img")

                    title = await title_el.inner_text() if title_el else "Unknown"
                    price_text = await price_el.inner_text() if price_el else "0"
                    href = await link_el.get_attribute("href") if link_el else ""
                    img_src = await img_el.get_attribute("src") if img_el else None

                    # Parse price
                    price = float(
                        price_text.replace("€", "").replace(",", ".").strip() or "0"
                    )

                    results.append(
                        SearchResult(
                            platform=self.platform,
                            external_id=href.split("/")[-1] if href else "",
                            title=title,
                            price=price,
                            currency="EUR",
                            image_url=img_src,
                            item_url=f"{self.base_url}{href}" if href and not href.startswith("http") else href,
                            seller_name=None,
                        )
                    )
                except Exception:
                    continue

        finally:
            await page.close()

        return results

    async def get_my_listings(self) -> list[Listing]:
        """Get user's active listings on Wallapop."""
        page = await self.get_page()
        listings = []

        try:
            # Navigate to user's published items
            # First, we need to find our own profile
            await page.goto(f"{self.base_url}/app/catalog")
            await self._delay()
            await page.wait_for_load_state("networkidle")

            # Wait for listing cards
            await page.wait_for_selector('[data-testid="catalog-item"]', timeout=10000)

            items = await page.query_selector_all('[data-testid="catalog-item"]')

            for item in items:
                try:
                    title_el = await item.query_selector('[data-testid="item-title"]')
                    price_el = await item.query_selector('[data-testid="item-price"]')
                    link_el = await item.query_selector("a")
                    img_el = await item.query_selector("img")
                    status_el = await item.query_selector('[data-testid="item-status"]')

                    title = await title_el.inner_text() if title_el else "Unknown"
                    price_text = await price_el.inner_text() if price_el else "0"
                    href = await link_el.get_attribute("href") if link_el else ""
                    img_src = await img_el.get_attribute("src") if img_el else None
                    status = await status_el.inner_text() if status_el else "active"

                    price = float(
                        price_text.replace("€", "").replace(",", ".").strip() or "0"
                    )

                    listings.append(
                        Listing(
                            platform=self.platform,
                            external_id=href.split("/")[-1] if href else "",
                            title=title,
                            price=price,
                            currency="EUR",
                            status=status.lower(),
                            image_url=img_src,
                            item_url=f"{self.base_url}{href}" if href and not href.startswith("http") else href,
                        )
                    )
                except Exception:
                    continue

        except Exception:
            pass
        finally:
            await page.close()

        return listings

    async def get_inbox(self) -> list[Conversation]:
        """Get user's conversations on Wallapop."""
        page = await self.get_page()
        conversations = []

        try:
            await page.goto(f"{self.base_url}/app/chat")
            await self._delay()
            await page.wait_for_load_state("networkidle")

            await page.wait_for_selector('[data-testid="conversation-item"]', timeout=10000)

            items = await page.query_selector_all('[data-testid="conversation-item"]')

            for item in items[:20]:
                try:
                    user_el = await item.query_selector('[data-testid="user-name"]')
                    preview_el = await item.query_selector('[data-testid="last-message"]')
                    avatar_el = await item.query_selector("img")
                    item_title_el = await item.query_selector('[data-testid="item-title"]')

                    user_name = await user_el.inner_text() if user_el else "Unknown"
                    preview = await preview_el.inner_text() if preview_el else ""
                    avatar = await avatar_el.get_attribute("src") if avatar_el else None
                    item_title = await item_title_el.inner_text() if item_title_el else None

                    # Get conversation ID from data attribute or href
                    conv_id = await item.get_attribute("data-conversation-id")
                    if not conv_id:
                        link = await item.query_selector("a")
                        if link:
                            href = await link.get_attribute("href")
                            conv_id = href.split("/")[-1] if href else ""

                    # Check for unread
                    unread_el = await item.query_selector('[data-testid="unread-badge"]')
                    unread = unread_el is not None

                    conversations.append(
                        Conversation(
                            platform=self.platform,
                            external_id=conv_id or "",
                            other_user_name=user_name,
                            other_user_avatar=avatar,
                            listing_title=item_title,
                            last_message_preview=preview,
                            unread=unread,
                        )
                    )
                except Exception:
                    continue

        except Exception:
            pass
        finally:
            await page.close()

        return conversations

    async def get_conversation(self, conversation_id: str) -> list[Message]:
        """Get messages in a Wallapop conversation."""
        page = await self.get_page()
        messages = []

        try:
            await page.goto(f"{self.base_url}/app/chat/{conversation_id}")
            await self._delay()
            await page.wait_for_load_state("networkidle")

            await page.wait_for_selector('[data-testid="message-bubble"]', timeout=10000)

            items = await page.query_selector_all('[data-testid="message-bubble"]')

            for item in items:
                try:
                    content_el = await item.query_selector('[data-testid="message-text"]')
                    time_el = await item.query_selector('[data-testid="message-time"]')

                    content = await content_el.inner_text() if content_el else ""
                    timestamp = await time_el.inner_text() if time_el else None

                    # Determine if message is from current user
                    is_me = await item.evaluate(
                        'el => el.classList.contains("outgoing") || el.getAttribute("data-is-mine") === "true"'
                    )

                    messages.append(
                        Message(
                            external_id="",
                            sender_name="Me" if is_me else "Other",
                            sender_is_me=is_me,
                            content=content,
                            timestamp=timestamp,
                        )
                    )
                except Exception:
                    continue

        except Exception:
            pass
        finally:
            await page.close()

        return messages

    async def send_message(self, conversation_id: str, text: str) -> bool:
        """Send a message in a Wallapop conversation."""
        page = await self.get_page()

        try:
            await page.goto(f"{self.base_url}/app/chat/{conversation_id}")
            await self._delay()
            await page.wait_for_load_state("networkidle")

            # Find message input
            input_selector = '[data-testid="message-input"], textarea[placeholder*="message"]'
            await page.wait_for_selector(input_selector, timeout=10000)

            # Type message
            await page.fill(input_selector, text)
            await self._delay()

            # Click send or press Enter
            send_button = '[data-testid="send-button"]'
            try:
                await page.click(send_button, timeout=2000)
            except Exception:
                # Fallback to pressing Enter
                await page.keyboard.press("Enter")

            await self._delay()
            return True

        except Exception:
            return False
        finally:
            await page.close()
