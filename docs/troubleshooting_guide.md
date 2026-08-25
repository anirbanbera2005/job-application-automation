### 33. `docs/troubleshooting_guide.md`
```markdown
# Troubleshooting Guide

### 1. PDF Conversion Fails or Hangs
**Symptom:** The script pauses indefinitely during resume customization.
**Cause:** Microsoft Word has spawned an invisible ghost process (`winword.exe`) that is blocking the COM interface.
**Fix:**
- Run Option 12 in the main menu to clean the scratch directory.
- Open Windows Task Manager and manually kill all instances of `Microsoft Word`.
- Ensure Word is fully activated and does not show a "Sign in" popup upon launch.

### 2. Emails are Rejected by Gmail (SMTP Authentication Error)
**Symptom:** `smtplib.SMTPAuthenticationError`
**Cause:** You are using your normal Gmail password. Google blocks standard passwords for third-party scripts.
**Fix:** 
- Go to Google Account -> Security -> 2-Step Verification -> App Passwords.
- Generate a new 16-character App Password.
- Update `GMAIL_APP_PASSWORD` in your `.env` file.

### 3. Scraper Finds Zero Results
**Symptom:** Scraper runs but returns 0 valid leads.
**Cause:** `session.json` cookies have expired, or LinkedIn has changed their DOM structure.
**Fix:** Run Option 2 from the main menu to re-authenticate and refresh the cookie state.