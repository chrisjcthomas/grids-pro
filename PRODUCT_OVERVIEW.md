# Grids Pro: Product Overview

## 1. Product Vision
**Grids Pro** is a modern, high-performance Instagram desktop workstation designed to revive and evolve the experience of the original "Grids" application. It focuses on high-density visual browsing, multi-account productivity, and a clean, responsive interface tailored for photographers, creators, and power users who prefer a dedicated desktop environment over the standard web or mobile UI.

### Core Philosophy
*   **Visual First:** Maximum media density with adaptive grid layouts.
*   **Workstation Grade:** Built for multi-account workflows and creator efficiency.
*   **Native Performance:** A responsive PySide6 application that feels lightweight and robust.
*   **Security by Design:** Industry-standard protection for session tokens and privacy.

---

## 2. Feature Specification

### Current Implementation (MVP)
*   **Deterministic 1080p Grid:** A fixed viewport grid that intelligently scales between 3 and 7 columns, ensuring 2-3 rows are always visible at 1080p resolution.
*   **Compact Stories Rail:** A space-efficient, horizontal story tray with unseen-ring styling and click-to-view functionality.
*   **UI-First DM Drawer:** A persistent right-side panel for messaging with realistic conversation list placeholders and tabbed navigation (Primary/General).
*   **Navigation History:** A robust stack-based navigation system with "Back" button logic that intelligently handles page transitions and UI overlays.
*   **Security Remediation:** System Keyring integration for session token storage and a regex-based redacting filter for logs.

### Planned Features
*   **Multi-Account Hub:** Seamless switching between personal, creator, and business profiles.
*   **Live DM Sync:** Transition from UI-first placeholders to real-time message fetching and sending.
*   **Advanced Post Composer:** Desktop-native uploading for posts, carousels, and stories with timeline trimming.
*   **Focus Modes:** Modes that hide feed/notifications to prevent distraction during content creation.
*   **AI Helpers:** Smart hashtag suggestions and auto-redaction of PII in screenshots/logs.

---

## 3. Tech Stack

| Component | Technology | Rationale |
| :--- | :--- | :--- |
| **Language** | Python 3.12 | Balance of development speed and library ecosystem. |
| **UI Framework** | PySide6 (Qt 6) | High-performance, cross-platform native UI components. |
| **API Interface** | `instagrapi` | Comprehensive wrapper for Instagram's internal/private API. |
| **Type Safety** | Pyrefly | Meta's Rust-based static type checker for early bug detection. |
| **Security** | `keyring` | Native system secure storage for sensitive session tokens. |
| **Testing** | `pytest` + `pytest-qt` | Automated functional UI testing and signal verification. |
| **Styling** | Vanilla QSS | Modern CSS-like styling for a sleek, "Dark Mode" aesthetic. |

---

## 4. Data & API Architecture

### Data Sources
Grids Pro interacts with Instagram via the `instagrapi` library, utilizing a combination of:
1.  **Web API:** For login, two-factor authentication (2FA), and basic feed fetching.
2.  **GraphQL Endpoints:** For high-performance data retrieval of stories and post metadata.
3.  **Private API:** For advanced actions like DM management and media uploads.

### Endpoint Mapping
*   **Login:** `accounts/login/ajax/` (Web-based with CSRF protection).
*   **2FA:** `accounts/login/ajax/two_factor/`.
*   **Stories:** `api/v1/feed/reels_tray/`.
*   **Feed:** `api/v1/feed/timeline/` with GraphQL fallbacks for media richness.

### Persistence
*   **Metadata:** Non-sensitive user info stored in `grids_2.0/sessions/*.json`.
*   **Sensitive Tokens:** `sessionid` and `ds_user_id` stored in the system's native Credential Manager (Windows) or Keychain (macOS).
*   **Cache:** Image thumbnails cached locally in `grids_2.0/cache/` using MD5 hashing of URLs.

---

## 5. Quality Assurance & Testing

### Static Analysis
The project maintains a **zero-error** policy in **Pyrefly**. Every architectural change is verified for:
*   Null safety (handling `NoneType` results from APIs).
*   PySide6 namespace compliance.
*   Variable shadowing and shadowing of Qt built-ins.

### Automated UI Testing
The `tests/` suite uses `MockClient` to simulate API responses, allowing for:
*   **Toolbar Integrity:** Verifying 12+ icon mappings and tooltips.
*   **Navigation Logic:** Testing the `Feed -> Search -> Reels` history sequences.
*   **Layout Math:** Verifying the "1080p Grid Policy" under various viewport sizes.
*   **Signal Safety:** Ensuring UI signals (like `story_clicked`) emit correct payloads.

---

## 6. How to Run & Test
1.  **Setup:** `pip install -r requirements.txt`
2.  **Launch:** `python main.py`
3.  **Test:** `pytest tests/`
4.  **Lint:** `pyrefly check`
