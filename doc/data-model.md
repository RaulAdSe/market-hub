# Data Model Specification

## Overview

A unified data model that normalizes entities from Vinted and Wallapop into a common schema.

---

## Core Entities

### Platform

Represents a marketplace platform.

```python
class Platform(Base):
    __tablename__ = "platforms"

    id: str              # "vinted" | "wallapop"
    name: str            # Display name
    base_url: str        # API base URL
    enabled: bool        # Whether connector is active
```

---

### Credential

Stores authentication data per platform (encrypted).

```python
class Credential(Base):
    __tablename__ = "credentials"

    id: int
    platform_id: str             # FK to platforms
    user_identifier: str         # Username or email
    auth_token: str              # Encrypted token/cookie
    refresh_token: str | None    # If applicable
    expires_at: datetime | None  # Token expiration
    created_at: datetime
    updated_at: datetime
```

---

### Listing

A unified representation of an item listed for sale.

```python
class Listing(Base):
    __tablename__ = "listings"

    id: int

    # Internal fields
    title: str
    description: str
    price: Decimal
    currency: str                 # EUR, etc.
    category: str | None
    condition: str | None         # new, good, fair, etc.
    images: list[str]             # Local paths or URLs
    status: ListingStatus         # draft, active, sold, deleted
    created_at: datetime
    updated_at: datetime

    # Platform mappings (one listing can exist on multiple platforms)
    platform_listings: list[PlatformListing]
```

```python
class ListingStatus(Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    SOLD = "sold"
    RESERVED = "reserved"
    DELETED = "deleted"
```

---

### PlatformListing

Links a unified Listing to its representation on each platform.

```python
class PlatformListing(Base):
    __tablename__ = "platform_listings"

    id: int
    listing_id: int              # FK to listings
    platform_id: str             # FK to platforms
    external_id: str             # ID on the platform (e.g., Vinted item ID)
    external_url: str            # Direct link to listing
    status: str                  # Platform-specific status
    posted_at: datetime | None
    synced_at: datetime          # Last sync timestamp
```

---

### Conversation

A message thread with another user.

```python
class Conversation(Base):
    __tablename__ = "conversations"

    id: int
    platform_id: str             # FK to platforms
    external_id: str             # Conversation ID on platform

    # Other party
    other_user_id: str
    other_user_name: str
    other_user_avatar: str | None

    # Related listing (if any)
    listing_id: int | None       # FK to listings (if we own the listing)
    external_listing_id: str | None
    external_listing_title: str | None

    # Metadata
    unread_count: int
    last_message_at: datetime | None
    created_at: datetime
    updated_at: datetime

    messages: list[Message]
```

---

### Message

An individual message within a conversation.

```python
class Message(Base):
    __tablename__ = "messages"

    id: int
    conversation_id: int         # FK to conversations
    external_id: str             # Message ID on platform

    sender_id: str               # User ID of sender
    sender_is_me: bool           # Whether we sent this

    content: str
    content_type: MessageType    # text, image, offer, system

    sent_at: datetime
    read: bool
```

```python
class MessageType(Enum):
    TEXT = "text"
    IMAGE = "image"
    OFFER = "offer"
    SYSTEM = "system"
```

---

### SavedSearch

Stores search queries for monitoring.

```python
class SavedSearch(Base):
    __tablename__ = "saved_searches"

    id: int
    name: str                    # User-defined name
    query: str                   # Search text
    filters: dict                # JSON of filter criteria
    platforms: list[str]         # Which platforms to search
    notify: bool                 # Send alerts for new results
    last_checked_at: datetime | None
    created_at: datetime
```

---

### SearchResult

Cached search results (optional, for deduplication).

```python
class SearchResult(Base):
    __tablename__ = "search_results"

    id: int
    saved_search_id: int | None  # FK to saved_searches
    platform_id: str
    external_id: str             # Item ID on platform

    title: str
    price: Decimal
    currency: str
    image_url: str | None
    item_url: str
    seller_name: str

    first_seen_at: datetime
    last_seen_at: datetime
```

---

## Field Mappings

### Listing Field Mapping

| Unified Field | Vinted | Wallapop |
|--------------|--------|----------|
| title | title | title |
| description | description | description |
| price | price_numeric | price |
| currency | currency | currency |
| category | catalog_id → name | category_id → name |
| condition | status | condition |
| images | photos[].url | images[].url |

### Conversation Field Mapping

| Unified Field | Vinted | Wallapop |
|--------------|--------|----------|
| external_id | id | id |
| other_user_id | opposite_user.id | with_user.id |
| other_user_name | opposite_user.login | with_user.name |
| unread_count | unread_count | unread_messages |

---

## Database Schema (SQLite)

```sql
CREATE TABLE platforms (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    base_url TEXT NOT NULL,
    enabled INTEGER DEFAULT 1
);

CREATE TABLE credentials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform_id TEXT NOT NULL REFERENCES platforms(id),
    user_identifier TEXT NOT NULL,
    auth_token TEXT NOT NULL,
    refresh_token TEXT,
    expires_at TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    price REAL NOT NULL,
    currency TEXT DEFAULT 'EUR',
    category TEXT,
    condition TEXT,
    images TEXT,  -- JSON array
    status TEXT DEFAULT 'draft',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE platform_listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL REFERENCES listings(id),
    platform_id TEXT NOT NULL REFERENCES platforms(id),
    external_id TEXT NOT NULL,
    external_url TEXT,
    status TEXT,
    posted_at TEXT,
    synced_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(platform_id, external_id)
);

CREATE TABLE conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform_id TEXT NOT NULL REFERENCES platforms(id),
    external_id TEXT NOT NULL,
    other_user_id TEXT,
    other_user_name TEXT,
    other_user_avatar TEXT,
    listing_id INTEGER REFERENCES listings(id),
    external_listing_id TEXT,
    external_listing_title TEXT,
    unread_count INTEGER DEFAULT 0,
    last_message_at TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(platform_id, external_id)
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id),
    external_id TEXT NOT NULL,
    sender_id TEXT,
    sender_is_me INTEGER,
    content TEXT,
    content_type TEXT DEFAULT 'text',
    sent_at TEXT,
    read INTEGER DEFAULT 0,
    UNIQUE(conversation_id, external_id)
);

CREATE TABLE saved_searches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    query TEXT NOT NULL,
    filters TEXT,  -- JSON
    platforms TEXT,  -- JSON array
    notify INTEGER DEFAULT 0,
    last_checked_at TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

---

## Pydantic Schemas (API)

```python
from pydantic import BaseModel
from datetime import datetime
from decimal import Decimal

class ListingCreate(BaseModel):
    title: str
    description: str | None = None
    price: Decimal
    currency: str = "EUR"
    category: str | None = None
    condition: str | None = None
    images: list[str] = []
    platforms: list[str]  # ["vinted", "wallapop"]

class ListingResponse(BaseModel):
    id: int
    title: str
    description: str | None
    price: Decimal
    currency: str
    status: str
    platform_listings: list[PlatformListingResponse]
    created_at: datetime

class ConversationResponse(BaseModel):
    id: int
    platform: str
    other_user_name: str
    listing_title: str | None
    unread_count: int
    last_message_at: datetime | None
    last_message_preview: str | None

class SearchResultResponse(BaseModel):
    platform: str
    external_id: str
    title: str
    price: Decimal
    currency: str
    image_url: str | None
    item_url: str
    seller_name: str
```
