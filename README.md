# Recruitment and Outreach Automation System

A robust, production-ready system to automate cold outreach to recruiters on LinkedIn for C2C contract positions.

## Architecture Highlights
- Layered Python 3.12 architecture.
- Thread-safe COM locking for docx2pdf.
- IMAP reply sync and automatic threading.
- Anti-throttling delays and retry mechanisms.

## Installation
1. Install Python 3.12+
2. Run `pip install -r requirements.txt`
3. Run `playwright install`
4. Copy `.env.example` to `.env` and fill credentials.
5. Execute `python main.py`