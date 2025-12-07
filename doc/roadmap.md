# Development Roadmap

## Phase 0: Browser Automation POC

**Goal**: Verify Playwright + Google OAuth login works for both platforms.

### Tasks
- [ ] Set up Playwright
  - [ ] Install Playwright and Chromium
  - [ ] Create basic test script
- [ ] Test Vinted login flow
  - [ ] Navigate to login page
  - [ ] Click "Sign in with Google"
  - [ ] Complete OAuth manually (visible browser)
  - [ ] Verify session is established
  - [ ] Save session to JSON file
  - [ ] Test session restore (headless)
- [ ] Test Wallapop login flow
  - [ ] Same steps as Vinted
- [ ] Test basic page interactions
  - [ ] Search for items (both platforms)
  - [ ] Navigate to inbox
  - [ ] Extract data from DOM

**Deliverable**: Working login + session persistence for both platforms.

---

## Phase 1: Core Backend + Browser Manager

**Goal**: Set up FastAPI with Playwright browser management.

### Tasks
- [ ] Initialize Python project
  - [ ] Create virtual environment
  - [ ] Set up `pyproject.toml`
  - [ ] Configure ruff + black
- [ ] Implement BrowserManager
  - [ ] Singleton browser instance
  - [ ] Context per platform
  - [ ] Session load/save
  - [ ] Login flow (visible browser)
  - [ ] Session validation check
- [ ] Set up FastAPI app
  - [ ] `main.py` entry point
  - [ ] Lifespan events (start/stop browser)
  - [ ] Router modules
  - [ ] Config management
- [ ] Set up database
  - [ ] SQLAlchemy models
  - [ ] Alembic migrations
  - [ ] SQLite for development

**Deliverable**: FastAPI server with working browser automation.

---

## Phase 2: Platform Connectors (Playwright-based)

**Goal**: Implement connectors that scrape platform UIs.

### Vinted Connector
- [ ] Implement base connector class
- [ ] `search(query, filters)` - scrape search results
- [ ] `get_my_listings()` - scrape user's items page
- [ ] `get_inbox()` - scrape conversation list
- [ ] `get_conversation(id)` - scrape message thread
- [ ] `send_message(conversation_id, text)` - type and send
- [ ] `create_listing(item)` - fill form and submit
- [ ] Identify and document CSS selectors
- [ ] Handle dynamic content loading
- [ ] Add human-like delays

### Wallapop Connector
- [ ] Same methods as Vinted
- [ ] Handle SPA behavior (wait for network idle)
- [ ] Identify and document CSS selectors

**Deliverable**: Both connectors working with unified interface.

---

## Phase 3: Core API Endpoints

**Goal**: Expose unified REST endpoints.

### Auth Endpoints
- [ ] `POST /auth/{platform}/login` - Trigger OAuth flow (opens browser)
- [ ] `GET /auth/{platform}/status` - Check if session valid
- [ ] `POST /auth/{platform}/logout` - Clear session

### Search Endpoints
- [ ] `GET /search` - Search across platforms
  - Query params: `q`, `platform`, `min_price`, `max_price`
  - Returns unified results
- [ ] `POST /searches` - Save a search
- [ ] `GET /searches` - List saved searches
- [ ] `DELETE /searches/{id}` - Delete saved search

### Listings Endpoints
- [ ] `GET /listings` - Get all my listings (unified)
- [ ] `GET /listings/{id}` - Get single listing
- [ ] `POST /listings` - Create listing
  - Body includes target platforms
- [ ] `DELETE /listings/{id}` - Delete listing

### Inbox Endpoints
- [ ] `GET /inbox` - Get all conversations (unified)
- [ ] `GET /inbox/{id}` - Get conversation with messages
- [ ] `POST /inbox/{id}/messages` - Send message

**Deliverable**: Complete REST API.

---

## Phase 4: CLI Interface

**Goal**: Command-line tool for daily use.

### Commands
```bash
# Authentication
secondhand login vinted      # Opens browser for OAuth
secondhand login wallapop
secondhand status            # Show login status for all platforms

# Search
secondhand search "iphone 12" --max-price 300
secondhand search "nike" --platform vinted

# Listings
secondhand listings          # Show all my listings
secondhand listings --platform wallapop

# Inbox
secondhand inbox             # Show all conversations
secondhand inbox 123         # Show specific conversation
secondhand reply 123 "Is this still available?"
```

### Implementation
- [ ] Use `typer` or `click` for CLI framework
- [ ] Pretty output with `rich`
- [ ] Config file for defaults (~/.secondhand/config.yaml)

**Deliverable**: Functional CLI for daily operations.

---

## Phase 5: Background Sync (Optional)

**Goal**: Automatic polling for updates.

### Tasks
- [ ] Set up APScheduler
- [ ] Implement inbox polling
  - [ ] Configurable interval (default: 5 min)
  - [ ] Store last-checked timestamp
  - [ ] Detect new messages
- [ ] Desktop notifications (optional)
  - [ ] Use `plyer` or system notifications
- [ ] Listing status sync
  - [ ] Detect sold items
  - [ ] Update local database

**Deliverable**: Auto-sync without manual refresh.

---

## Phase 6: Web UI (Optional)

**Goal**: Browser-based dashboard.

### Tasks
- [ ] Choose approach: React or server-rendered (Jinja2)
- [ ] Unified inbox view
  - [ ] List conversations from both platforms
  - [ ] Unread indicators
  - [ ] Click to view thread
- [ ] Listings management
  - [ ] View all listings
  - [ ] Status indicators (active, sold)
  - [ ] Create new listing form
- [ ] Search interface
  - [ ] Search input with filters
  - [ ] Results grid with platform badges
- [ ] Real-time updates
  - [ ] WebSocket or polling

**Deliverable**: Web dashboard.

---

## Technical Debt & Improvements

- [ ] Add comprehensive tests (pytest + playwright)
- [ ] Improve error handling and messages
- [ ] Add request rate limiting / delays
- [ ] Implement proper logging
- [ ] Session encryption at rest
- [ ] Docker containerization
- [ ] CI/CD setup

---

## Milestones Summary

| Milestone | Description | Status |
|-----------|-------------|--------|
| M0 | Playwright POC working | Not Started |
| M1 | Backend + BrowserManager | Not Started |
| M2 | Connectors complete | Not Started |
| M3 | API complete | Not Started |
| M4 | CLI usable | Not Started |
| M5 | Auto-sync | Not Started |
| M6 | Web UI | Not Started |

---

## Getting Started (Next Steps)

1. **Create project structure**
   ```bash
   mkdir -p src/{browser,connectors,routers,services,database,schemas}
   mkdir -p sessions tests
   touch src/__init__.py src/main.py src/config.py
   ```

2. **Set up environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install playwright fastapi uvicorn sqlalchemy
   playwright install chromium
   ```

3. **Create POC script** (`poc_login.py`)
   - Test Google OAuth login for Vinted
   - Save session
   - Test session restore

4. **Iterate on selectors**
   - Open browser in headed mode
   - Inspect elements on both platforms
   - Document working selectors in `api-research.md`
