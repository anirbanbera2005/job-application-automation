# 🤖 Job Application Automation

### 🚀 AI-powered job discovery, resume customization & recruiter outreach automation

> **Find → Analyze → Customize → Apply → Track → Follow Up**

An intelligent Python automation system that streamlines the job-search workflow using **AI, browser automation, Gmail, resume customization, recruiter discovery, and analytics**.

---

## ⚡ What It Does

```text
        🔎 JOB DISCOVERY
              │
              ▼
      ┌─────────────────┐
      │ Recruiter / Job │
      │    Scraping     │
      └────────┬────────┘
               │
               ▼
        🤖 AI MATCHING
               │
        ┌──────┴──────┐
        │             │
      ❌ Reject      ✅ Match
        │             │
        │             ▼
        │      📄 Resume AI
        │      Customization
        │             │
        │             ▼
        │       📧 Outreach
        │             │
        │             ▼
        │       📬 Reply Check
        │             │
        │             ▼
        │       🔁 Follow-up
        │             │
        └─────────────┤
                      ▼
                 📊 Analytics
```

---

## ✨ Features

| 🚀  | Feature              | Description                                |
| --- | -------------------- | ------------------------------------------ |
| 🔎  | **Job Discovery**    | Find relevant recruiters & opportunities   |
| 🤖  | **AI Matching**      | Score jobs against candidate profiles      |
| 📄  | **AI Resume**        | Customize resumes for specific jobs        |
| 📧  | **Email Automation** | Send personalized recruiter outreach       |
| 📬  | **Reply Detection**  | Detect recruiter responses via Gmail       |
| 🔁  | **Follow-ups**       | Automate follow-up communication           |
| 📊  | **Analytics**        | Track outreach & application activity      |
| 🎲  | **Dice Automation**  | Automate configured Dice application flows |
| 🗃️ | **CSV Storage**      | Lightweight application/outreach database  |

---

## 🧠 AI-Powered Pipeline

```text
Resume + Job Description
          │
          ▼
     🧠 AI Analysis
          │
          ▼
    📊 Match Score
          │
     ┌────┴────┐
     │         │
   < 75%     ≥ 75%
     │         │
   ❌ Skip     ▼
          📄 Customize
             Resume
               │
               ▼
          📧 Send Email
```

The current outreach pipeline uses a **75% match threshold** before continuing.

---

## 🛠️ Tech Stack

```text
🐍 Python
🎭 Playwright
🧠 Google Gemini
🌐 OpenRouter
⚡ Groq
📧 Gmail SMTP
📬 Gmail IMAP
📄 python-docx
📊 Pandas
✨ Rich CLI
🧪 Pytest
```

---

## 📂 Architecture

```text
job-application-automation/
│
├── 🤖 main.py
├── 🔎 linkedin_scraper.py
├── 🔐 linkedin_login.py
├── 📄 resume_customizer.py
├── 📧 gmail_sender.py
├── 📬 imap_reply_detector.py
├── 🔁 followup_sender.py
├── 🎲 dice_applier.py
├── 📊 analytics.py
├── 🗃️ csv_repository.py
├── ⚙️ config.py
├── 🎯 client_config.py
├── 💬 email_templates.py
├── 🧠 prompt_templates.py
│
├── clients/
├── tests/
├── analytics/
├── scratch/
│
├── .env.example
├── requirements.txt
└── README.md
```

---

# 🚀 Quick Start

### 1️⃣ Clone

```bash
git clone https://github.com/anirbanbera2005/job-application-automation.git
cd job-application-automation
```

### 2️⃣ Create environment

```bash
python -m venv .venv
```

**Windows**

```bash
.venv\Scripts\activate
```

**Linux / macOS**

```bash
source .venv/bin/activate
```

### 3️⃣ Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 4️⃣ Configure `.env`

```env
LINKEDIN_EMAIL="your-email"
LINKEDIN_PASSWORD="your-password"

GMAIL_EMAIL="your-email@gmail.com"
GMAIL_APP_PASSWORD="your-app-password"

GEMINI_API_KEY="your-api-key"

DICE_EMAIL="your-email"
DICE_PASSWORD="your-password"
```

### 5️⃣ Run

```bash
python main.py
```

---

# 🎮 Interactive CLI

```text
╔══════════════════════════════════════════╗
║     🤖 JOB APPLICATION AUTOMATION       ║
╠══════════════════════════════════════════╣
║  [1] ⚙️  Setup Environment               ║
║  [2] 🔐 LinkedIn Login                   ║
║  [3] 🔎 Scrape Recruiters                ║
║  [4] 👀 View Recruiters                  ║
║  [5] 📄 Resume Customization             ║
║  [6] 📧 Send Emails                      ║
║  [7] 📬 Check Replies                    ║
║  [8] ⚡ Automated Batch Mode             ║
║  [9] 🔁 Send Follow-ups                  ║
║  [10] 📊 Analytics                       ║
║  [11] 📤 Export Reports                  ║
║  [14] 🎲 Dice Auto-Applier               ║
║  [13] 🚪 Exit                            ║
╚══════════════════════════════════════════╝
```

---

# 📊 Data Tracking

The system maintains lightweight CSV-based records:

```text
recruiters.csv
       │
       ▼
email_sent_history.csv
       │
       ├── 📧 Outreach
       ├── 📬 Replies
       ├── 🔁 Follow-ups
       └── 📊 Analytics
```

---

# 🔐 Security

⚠️ **Never commit credentials.**

Keep these local:

```text
.env
session.json
chrome_profile_dice/
private resumes
API keys
passwords
```

Use Gmail **App Passwords**, not your normal Gmail password.

---

# 🗺️ Roadmap

```text
✅ AI Job Matching
✅ Resume Customization
✅ Recruiter Scraping
✅ Gmail Outreach
✅ Reply Detection
✅ Follow-ups
✅ Analytics
✅ Dice Automation

🔮 Web Dashboard
🔮 Database Integration
🔮 More Job Platforms
🔮 Application Tracking
🔮 Human Approval Workflow
🔮 Docker Support
```

---

# ⚠️ Responsible Automation

This project is intended for **authorized and responsible automation**.

Always:

* Respect platform Terms of Service
* Keep candidate information accurate
* Review generated resumes/messages
* Avoid excessive requests
* Verify applications before submission

---

# 👨‍💻 Author

### **Anirban Bera**

🐙 GitHub:
https://github.com/anirbanbera2005

⭐ If you find this project useful, consider giving it a **star**!

---

<div align="center">

### 🚀 Automate the repetitive.

### 🧠 Let AI handle the intelligence.

### 🎯 Focus on getting hired.

**Made with ❤️ + Python + AI**

</div>
