"""Vinted platform connector."""

from src.browser.manager import BrowserManager
from src.config import settings
from src.connectors.base import (
    Conversation,
    Listing,
    MarketplaceConnector,
    Message,
    SearchResult,
)


class VintedConnector(MarketplaceConnector):
    """Connector for Vinted marketplace."""

    platform = "vinted"
    base_url = settings.vinted_base_url

    def __init__(self, browser_manager: BrowserManager):
        super().__init__(browser_manager)

    async def search(self, query: str, **filters) -> list[SearchResult]:
        """Search for items on Vinted."""
        page = await self.get_page()
        results = []

        try:
            # Build search URL
            url = f"{self.base_url}/catalog?search_text={query}"
            if "max_price" in filters:
                url += f"&price_to={filters['max_price']}"
            if "min_price" in filters:
                url += f"&price_from={filters['min_price']}"

            await page.goto(url)
            await self._delay()

            # Wait for results to load
            await page.wait_for_selector('[data-testid="grid-item"]', timeout=10000)

            # Extract items - selectors will need adjustment based on actual DOM
            items = await page.query_selector_all('[data-testid="grid-item"]')

            for item in items[:20]:  # Limit to first 20 results
                try:
                    title_el = await item.query_selector('[data-testid*="title"]')
                    price_el = await item.query_selector('[data-testid*="price"]')
                    link_el = await item.query_selector("a")
                    img_el = await item.query_selector("img")

                    title = await title_el.inner_text() if title_el else "Unknown"
                    price_text = await price_el.inner_text() if price_el else "0"
                    href = await link_el.get_attribute("href") if link_el else ""
                    img_src = await img_el.get_attribute("src") if img_el else None

                    # Parse price (remove currency symbol, handle commas)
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
                            item_url=f"{self.base_url}{href}" if href else "",
                            seller_name=None,
                        )
                    )
                except Exception:
                    continue  # Skip items that fail to parse

        finally:
            await page.close()

        return results

    async def get_my_listings(self) -> list[Listing]:
        """Get user's active listings on Vinted."""
        page = await self.get_page()
        listings = []

        try:
            await page.goto(f"{self.base_url}/member/items")
            await self._delay()

            # Wait for listings to load
            await page.wait_for_selector('[data-testid="closet-item"]', timeout=10000)

            items = await page.query_selector_all('[data-testid="closet-item"]')

            for item in items:
                try:
                    title_el = await item.query_selector('[data-testid*="title"]')
                    price_el = await item.query_selector('[data-testid*="price"]')
                    link_el = await item.query_selector("a")
                    img_el = await item.query_selector("img")

                    title = await title_el.inner_text() if title_el else "Unknown"
                    price_text = await price_el.inner_text() if price_el else "0"
                    href = await link_el.get_attribute("href") if link_el else ""
                    img_src = await img_el.get_attribute("src") if img_el else None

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
                            status="active",
                            image_url=img_src,
                            item_url=f"{self.base_url}{href}" if href else "",
                        )
                    )
                except Exception:
                    continue

        except Exception:
            pass  # Return empty list if page fails to load
        finally:
            await page.close()

        return listings

    async def get_inbox(self) -> list[Conversation]:
        """Get user's conversations on Vinted."""
        page = await self.get_page()
        conversations = []

        try:
            await page.goto(f"{self.base_url}/inbox")
            await self._delay()

            # Wait for inbox to load
            await page.wait_for_selector('[data-testid="conversation"]', timeout=10000)

            items = await page.query_selector_all('[data-testid="conversation"]')

            for item in items[:20]:
                try:
                    user_el = await item.query_selector('[data-testid="user-name"]')
                    preview_el = await item.query_selector('[data-testid="message-preview"]')
                    avatar_el = await item.query_selector("img")
                    link_el = await item.query_selector("a")

                    user_name = await user_el.inner_text() if user_el else "Unknown"
                    preview = await preview_el.inner_text() if preview_el else ""
                    avatar = await avatar_el.get_attribute("src") if avatar_el else None
                    href = await link_el.get_attribute("href") if link_el else ""

                    # Check for unread indicator
                    unread_el = await item.query_selector('[data-testid="unread"]')
                    unread = unread_el is not None

                    conversations.append(
                        Conversation(
                            platform=self.platform,
                            external_id=href.split("/")[-1] if href else "",
                            other_user_name=user_name,
                            other_user_avatar=avatar,
                            listing_title=None,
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
        """Get messages in a Vinted conversation."""
        page = await self.get_page()
        messages = []

        try:
            await page.goto(f"{self.base_url}/inbox/{conversation_id}")
            await self._delay()

            await page.wait_for_selector('[data-testid="message"]', timeout=10000)

            items = await page.query_selector_all('[data-testid="message"]')

            for item in items:
                try:
                    content_el = await item.query_selector('[data-testid="message-content"]')
                    sender_el = await item.query_selector('[data-testid="sender-name"]')
                    time_el = await item.query_selector("time")

                    content = await content_el.inner_text() if content_el else ""
                    sender = await sender_el.inner_text() if sender_el else "Unknown"
                    timestamp = await time_el.get_attribute("datetime") if time_el else None

                    # Determine if message is from current user
                    is_me = await item.evaluate(
                        'el => el.classList.contains("sent") || el.getAttribute("data-is-mine") === "true"'
                    )

                    messages.append(
                        Message(
                            external_id="",
                            sender_name=sender,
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
        """Send a message in a Vinted conversation."""
        page = await self.get_page()

        try:
            await page.goto(f"{self.base_url}/inbox/{conversation_id}")
            await self._delay()

            # Find message input
            input_selector = '[data-testid="message-input"], textarea[name="message"]'
            await page.wait_for_selector(input_selector, timeout=10000)

            # Type message
            await page.fill(input_selector, text)
            await self._delay()

            # Click send button
            send_button = '[data-testid="send-button"], button[type="submit"]'
            await page.click(send_button)
            await self._delay()

            return True

        except Exception:
            return False
        finally:
            await page.close()
