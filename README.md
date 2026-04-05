---
title: LeadHarvest
emoji: 🗺️
colorFrom: yellow
colorTo: gray
sdk: docker
pinned: false
---

# 🗺️ LeadHarvest — Google Maps Lead Scraper

A professional, production-ready lead generation tool built in Python.  
Scrapes business listings from Google Maps, extracts emails from websites, and exports everything to Excel — all from a beautiful web dashboard.

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd "C:\Users\Orcalo New\Documents\Leads Scraper"
pip install -r requirements.txt
```

> **Requirements:** Python 3.10+, Google Chrome installed on your machine.  
> `undetected-chromedriver` will auto-download the matching ChromeDriver.

---

### 2. Run the App

```bash
python app.py
```

You'll see:
```
🚀  Google Maps Lead Scraper is running!
    Open your browser at:  http://127.0.0.1:5000
```

---

### 3. Use the Dashboard

1. Open **http://127.0.0.1:5000** in your browser
2. Enter a **keyword** (e.g. `dentist`), a **city** (e.g. `London`), and the number of **leads** you want
3. Click **Generate Leads** — the live progress bar tracks results in real time
4. When done, click **Download Excel** to save your leads file

---

## 📁 Project Structure

```
lead_scraper/
├── scraper/
│   ├── __init__.py
│   ├── maps_scraper.py       # Google Maps scraper (undetected-chromedriver)
│   └── email_extractor.py    # Email extraction from business websites
├── templates/
│   └── dashboard.html        # Premium Flask dashboard UI
├── exports/                  # Auto-created — stores Excel output files
├── app.py                    # Flask app (routes, threading, state)
├── requirements.txt
└── README.md
```

---

## 📊 What Gets Extracted

| Field         | Description                           |
|---------------|---------------------------------------|
| Business Name | Full name from Google Maps listing    |
| Phone         | Primary phone number                  |
| Website       | Business website URL                  |
| Email(s)      | Emails scraped from the website       |
| Address       | Full street address                   |
| Rating        | Google star rating                    |
| Category      | Business category (e.g. "Restaurant") |

---

## ⚙️ Configuration

| Setting         | Location        | Default |
|-----------------|-----------------|---------|
| Max leads cap   | `app.py` line ~85 | 200   |
| Headless Chrome | `maps_scraper.py` `scrape_google_maps()` | `True` |
| Request timeout | `email_extractor.py` `_REQUEST_TIMEOUT` | 8s |
| Flask port      | `app.py` bottom | 5000   |

To debug visually (see the browser), set `headless=False` in `app.py`:
```python
leads = scrape_google_maps(..., headless=False, ...)
```

---

## 💰 Business & SaaS Upgrade Path

This codebase is designed to scale:

| Feature              | Status         | How to Add                       |
|----------------------|----------------|----------------------------------|
| Login / Auth         | Ready to add   | Flask-Login + SQLite users table |
| Credit system        | Ready to add   | Counter per user session/DB row  |
| Payment gateway      | Ready to add   | Stripe Checkout integration      |
| Multi-user SaaS      | Ready to add   | Replace `_state` dict with DB    |
| Proxy rotation       | Ready to add   | Pass proxies into `requests`     |
| Scheduled scraping   | Ready to add   | APScheduler or Celery            |

---

## 🛡️ Safety & Anti-Bot Notes

- Uses `undetected-chromedriver` to bypass Google's bot detection
- Random sleep intervals between every interaction (`1.2s – 3.5s`)
- Rotates user-agent strings for HTTP requests
- Hard cap on scroll attempts (60) prevents infinite loops
- All browser sessions are cleanly closed via `finally` blocks

---

## 📝 License

MIT — free to use, modify, and sell.
