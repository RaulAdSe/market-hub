# API Research: Vinted & Wallapop

## Chosen Approach: Browser Automation + OAuth

**Decision**: Use Playwright for browser automation with Google OAuth login.

**Rationale:**
- Both platforms support Google OAuth sign-in
- Browser automation is more stable than reverse-engineered APIs
- Session/cookie management is handled naturally by the browser
- Can interact with full UI functionality (posting, messaging, etc.)
- Less likely to break from API changes

---

## Authentication Strategy

### Google OAuth Flow

Both Vinted and Wallapop support "Sign in with Google". The flow:

1. **Launch browser** → Navigate to platform login page
2. **Click "Sign in with Google"** → Redirects to accounts.google.com
3. **Google OAuth** → User authenticates (or uses existing session)
4. **Redirect back** → Platform receives OAuth token, creates session
5. **Store browser context** → Playwright saves cookies/storage for reuse

### Persistent Sessions

Playwright can save and restore browser state:

```python
from playwright.async_api import async_playwright

async def login_and_save_session(platform: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # Visible for OAuth
        context = await browser.new_context()
        page = await context.new_page()

        if platform == "vinted":
            await page.goto("https://www.vinted.es/member/login")
            # Click Google OAuth button, user completes login
            await page.click('[data-testid="google-login-button"]')

        elif platform == "wallapop":
            await page.goto("https://es.wallapop.com/login")
            # Click Google OAuth button
            await page.click('[data-testid="google-login"]')

        # Wait for redirect back and session to establish
        await page.wait_for_url("**/member/**")  # or appropriate URL

        # Save session state
        await context.storage_state(path=f"sessions/{platform}_session.json")
        await browser.close()

async def load_session(platform: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            storage_state=f"sessions/{platform}_session.json"
        )
        return browser, context
```

### Session Management

```
sessions/
├── vinted_session.json      # Vinted cookies + localStorage
└── wallapop_session.json    # Wallapop cookies + localStorage
```

**Session expiry handling:**
- Check if session is valid on startup
- If expired, prompt user to re-authenticate (launch visible browser)
- Store expiry timestamps to proactively refresh

---

## Platform-Specific Details

### Vinted (Browser Automation)

**Login URL**: `https://www.vinted.es/member/login` (adjust country domain)

**Key pages to automate:**
| Action | URL Pattern |
|--------|-------------|
| My items | `/member/items` |
| Inbox | `/inbox` |
| Conversation | `/inbox/{conversation_id}` |
| Search | `/catalog?search_text={query}` |
| Create listing | `/items/new` |
| Item details | `/items/{item_id}` |

**Selectors to identify (inspect in browser):**
- Login buttons
- Item cards in search results
- Inbox conversation list
- Message input field
- Create listing form fields

### Wallapop (Browser Automation)

**Login URL**: `https://es.wallapop.com/login`

**Key pages to automate:**
| Action | URL Pattern |
|--------|-------------|
| My items | `/user/{user_id}/published` |
| Inbox | `/chat` |
| Conversation | `/chat/{conversation_id}` |
| Search | `/search?keywords={query}` |
| Create listing | `/upload` |
| Item details | `/item/{item_id}` |

**Note**: Wallapop is more SPA-like, may need to wait for dynamic content.

---

## Playwright Setup

### Installation

```bash
pip install playwright
playwright install chromium  # Download browser binary
```

### Browser Options

```python
# Development: visible browser for debugging
browser = await p.chromium.launch(headless=False, slow_mo=100)

# Production: headless for speed
browser = await p.chromium.launch(headless=True)
```

### Handling Dynamic Content

```python
# Wait for specific element
await page.wait_for_selector('.item-card')

# Wait for network idle (SPA loading)
await page.wait_for_load_state('networkidle')

# Wait for specific text
await page.wait_for_selector('text=Your items')
```

---

## Data Extraction Patterns

### Search Results

```python
async def search_vinted(page, query: str) -> list[dict]:
    await page.goto(f"https://www.vinted.es/catalog?search_text={query}")
    await page.wait_for_selector('.feed-grid__item')

    items = await page.query_selector_all('.feed-grid__item')
    results = []

    for item in items:
        title = await item.query_selector('.item-title')
        price = await item.query_selector('.item-price')
        results.append({
            "title": await title.inner_text() if title else None,
            "price": await price.inner_text() if price else None,
            # ... more fields
        })

    return results
```

### Inbox Messages

```python
async def get_inbox_vinted(page) -> list[dict]:
    await page.goto("https://www.vinted.es/inbox")
    await page.wait_for_selector('.conversation-item')

    conversations = await page.query_selector_all('.conversation-item')
    # Extract conversation list...
```

---

## Comparison: Browser Automation vs API Wrappers

| Aspect | Browser Automation | API Wrappers |
|--------|-------------------|--------------|
| Stability | High (uses real UI) | Medium (may break) |
| Speed | Slower | Faster |
| Completeness | Full functionality | Partial |
| Auth | OAuth supported | Cookie/token hacks |
| Maintenance | Selector updates | Endpoint updates |
| Detection risk | Lower | Higher |
| Resource usage | Higher (browser) | Lower |

**Verdict**: Browser automation is the better choice for a personal tool where reliability matters more than speed.

---

## Libraries

```bash
# Core
pip install playwright
pip install fastapi uvicorn

# Database
pip install sqlalchemy aiosqlite

# Utilities
pip install pydantic pydantic-settings
pip install python-dotenv
```

---

## Security Considerations

### Session Storage
- Store session files outside of git (`sessions/` in `.gitignore`)
- Consider encrypting session files at rest
- Don't share session files (contain auth tokens)

### Google Account
- Use app-specific password or OAuth tokens where possible
- Enable 2FA on Google account
- Monitor for suspicious login alerts

---

## Legal/ToS Notes

Browser automation with real user interaction is a grey area:
- You're using the platforms as intended (via browser)
- Automation speed should mimic human behavior
- Personal use only, no commercial scraping
- Still technically against most ToS, but lower risk than API scraping
