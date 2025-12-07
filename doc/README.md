# Second Hand Centralizer

A personal tool to unify Vinted and Wallapop accounts into a single dashboard for managing listings, inboxes, and product searches.

## Problem Statement

Managing sales and purchases across multiple second-hand marketplaces (Vinted, Wallapop) requires:
- Checking two separate inboxes
- Searching for products on both platforms independently
- Posting items twice when cross-listing
- Manually tracking which items are sold where

## Goals

1. **Unified Inbox** - View and respond to messages from both platforms in one place
2. **Cross-Platform Search** - Search for items across Vinted and Wallapop simultaneously
3. **Centralized Listings** - View all your active listings, post to one or both platforms
4. **Sync Status** - When an item sells on one platform, track/update status on the other

## Tech Stack

- **Backend**: FastAPI (Python)
- **Database**: SQLite (start simple, migrate to PostgreSQL if needed)
- **Frontend**: TBD (CLI first, then web UI)
- **Platform Connectors**: Unofficial Python wrappers/scrapers

## Scope (Personal Use)

This is a personal project for managing individual accounts. It is **not**:
- A commercial product
- A high-volume automation tool
- A reseller/business platform

## Risks & Considerations

- **Terms of Service**: Both platforms restrict automated access/scraping
- **API Stability**: Unofficial APIs may break when platforms update
- **Account Risk**: Aggressive automation could lead to account suspension
- **Maintenance**: Scrapers require ongoing updates

## Project Status

Planning phase - gathering requirements and researching API options.
