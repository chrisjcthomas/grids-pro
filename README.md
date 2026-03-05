# Grids Pro

**Grids Pro** is a high-performance Instagram desktop workstation built with Python and PySide6. It aims to provide a native, visual-first browsing experience optimized for large screens and power users.

## Key Features
- **Deterministic Grid:** Adaptive layouts (3-7 columns) optimized for 1080p.
- **Story Viewer:** Compact and interactive story tray.
- **Secure Messaging:** Dedicated UI-first DM drawer.
- **Security:** Native system Keychain integration for session management.

## Project Documents
For a deep dive into the product vision, tech stack, and API architecture, please see:
- [PRODUCT_OVERVIEW.md](./PRODUCT_OVERVIEW.md)

## Quick Start
1.  **Clone the repository.**
2.  **Setup Virtual Environment:**
    ```powershell
    python -m venv venv
    .\venv\Scripts\activate
    ```
3.  **Install Dependencies:**
    ```powershell
    pip install -r grids_2.0/requirements.txt
    ```
4.  **Run Application:**
    ```powershell
    cd grids_2.0
    python main.py
    ```

## Development & Quality
- **Static Analysis:** Uses [Pyrefly](https://pyrefly.org/) for Rust-speed type checking. Run `pyrefly check` from the `grids_2.0` directory.
- **Automated Testing:** Uses `pytest-qt`. Run `pytest tests/` from the project root.

---
*Inspired by the original Grids for Instagram.*
