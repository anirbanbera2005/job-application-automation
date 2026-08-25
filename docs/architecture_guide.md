### 30. `docs/architecture_guide.md`
```markdown
# Architecture Guide

The system uses a strictly layered architecture to decouple web scraping, AI document processing, and SMTP/IMAP network protocols.

## Layers

1. **Presentation Layer (`main.py`)**: 
   Uses the `rich` library to provide a terminal-based dashboard. Handles user input and triggers business logic.
   
2. **Automation Layer (`linkedin_scraper.py`, `linkedin_login.py`)**:
   Uses Playwright Chromium to emulate human browsing. Intercepts the system clipboard to extract obfuscated LinkedIn URLs and evaluates DOM nodes for email regex matching.

3. **AI & Processing Layer (`resume_customizer.py`)**:
   - Manages PDF to DOCX conversions using `pdf2docx`.
   - Parses DOCX XML layers to extract professional summaries and skills.
   - Calls Gemini/OpenRouter APIs via JSON strict prompting.
   - Re-writes DOCX run-by-run to preserve exact fonts, margins, and colors.
   - Uses `win32com` (`docx2pdf`) protected by a thread-safe File Mutex (`lock_util.py`) to convert back to PDF safely.

4. **Network & Communications Layer (`gmail_sender.py`, `imap_reply_detector.py`)**:
   - Manages `smtplib` over STARTTLS/SSL.
   - Assigns unique `Message-ID` headers to outbound cold emails.
   - Manages IMAP scans using `In-Reply-To` and `References` headers to thread follow-ups natively in Gmail.

5. **Data Layer (`csv_repository.py`)**:
   Flat CSV tables (`recruiters.csv`, `email_sent_history.csv`) wrapped in Pandas DataFrames. Implements auto-migration of headers and file-locking for thread safety.