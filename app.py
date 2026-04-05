"""
app.py
------
Flask application entry point for the Google Maps Lead Scraper dashboard.

Routes:
    GET  /          — Renders the dashboard UI
    POST /scrape    — Runs scraper + email extractor, returns JSON results
    GET  /download  — Downloads the latest results as an Excel file
    GET  /status    — Returns current progress (for polling)
"""

import os
import io
import json
import logging
import threading
from datetime import datetime
from pathlib import Path

import pandas as pd
from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    send_file,
    abort,
)

from scraper.maps_scraper import scrape_google_maps
from scraper.email_extractor import enrich_leads_with_emails

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = Flask(__name__)
app.secret_key = os.urandom(24)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# In-memory state (single-user; replace with DB for multi-user SaaS)
# ---------------------------------------------------------------------------

_state = {
    "status": "idle",        # idle | running | done | error
    "progress": 0,           # leads collected so far
    "total": 0,              # requested lead count
    "leads": [],             # list[dict] results
    "message": "",           # human-readable status message
    "excel_path": "",        # absolute path to last generated Excel file
    "csv_path": "",          # absolute path to last generated CSV file
}
_state_lock = threading.Lock()

# Directory for exported files
EXPORTS_DIR = Path(__file__).parent / "exports"
EXPORTS_DIR.mkdir(exist_ok=True)


# ---------------------------------------------------------------------------
# Background scraping thread
# ---------------------------------------------------------------------------

def _run_scrape_job(keyword: str, city: str, max_leads: int) -> None:
    """
    Background thread: runs the Google Maps scraper then email enrichment,
    updates _state throughout so the front-end can poll for progress.
    """
    def _progress_cb(current: int, total: int) -> None:
        with _state_lock:
            _state["progress"] = current
            _state["total"] = total
            _state["message"] = f"Collecting lead {current} of {total}…"

    try:
        with _state_lock:
            _state.update(
                status="running",
                progress=0,
                total=max_leads,
                leads=[],
                message=f"Searching Google Maps for '{keyword}' in {city}…",
                excel_path="",
            )

        # ── Step 1: Scrape Google Maps ─────────────────────────────────────
        leads = scrape_google_maps(
            keyword=keyword,
            city=city,
            max_leads=max_leads,
            headless=True,
            progress_callback=_progress_cb,
        )

        with _state_lock:
            _state["message"] = f"Extracting emails from {len(leads)} websites…"

        # ── Step 2: Enrich with emails ─────────────────────────────────────
        leads = enrich_leads_with_emails(leads)

        # ── Step 3: Save to Excel ──────────────────────────────────────────
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"leads_{keyword.replace(' ', '_')}_{city.replace(' ', '_')}_{timestamp}.xlsx"
        excel_path = EXPORTS_DIR / filename

        col_names = ["Business Name", "Phone", "Website", "Email(s)",
                     "Address", "Rating", "Category"]
        df = pd.DataFrame(leads, columns=[
            "name", "phone", "website", "email", "address", "rating", "category"
        ])
        df.columns = col_names

        # Save Excel
        df.to_excel(excel_path, index=False, engine="openpyxl")

        # Save CSV
        csv_filename = filename.replace(".xlsx", ".csv")
        csv_path = EXPORTS_DIR / csv_filename
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")

        with _state_lock:
            _state.update(
                status="done",
                leads=leads,
                progress=len(leads),
                total=max_leads,
                message=f"Done! {len(leads)} leads collected.",
                excel_path=str(excel_path),
                csv_path=str(csv_path),
            )
        logger.info("Scrape job complete. %d leads saved to %s", len(leads), excel_path)

    except Exception as exc:
        logger.exception("Scrape job crashed: %s", exc)
        with _state_lock:
            _state.update(
                status="error",
                message=f"Error: {exc}",
                excel_path="",
                csv_path="",
            )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Render the main dashboard."""
    return render_template("dashboard.html")


@app.route("/scrape", methods=["POST"])
def scrape():
    """
    Start a background scrape job.
    Accepts JSON body: { keyword, city, max_leads }
    Returns 202 Accepted immediately.
    """
    with _state_lock:
        if _state["status"] == "running":
            return jsonify({"error": "A scrape job is already running. Please wait."}), 409

    data = request.get_json(force=True, silent=True) or {}
    keyword = str(data.get("keyword", "")).strip()
    city = str(data.get("city", "")).strip()
    try:
        max_leads = max(1, min(int(data.get("max_leads", 20)), 200))
    except (ValueError, TypeError):
        max_leads = 20

    if not keyword or not city:
        return jsonify({"error": "keyword and city are required."}), 400

    thread = threading.Thread(
        target=_run_scrape_job,
        args=(keyword, city, max_leads),
        daemon=True,
    )
    thread.start()
    return jsonify({"message": "Scrape started.", "status": "running"}), 202


@app.route("/status")
def status():
    """
    Poll endpoint — returns current job state as JSON.
    Front-end polls this every ~1.5 s while status == 'running'.
    """
    with _state_lock:
        return jsonify({
            "status": _state["status"],
            "progress": _state["progress"],
            "total": _state["total"],
            "message": _state["message"],
            "leads": _state["leads"] if _state["status"] == "done" else [],
            "has_file": bool(_state["excel_path"]),
            "has_csv": bool(_state["csv_path"]),
        })


@app.route("/download")
def download():
    """Stream the most recently generated Excel file to the browser."""
    with _state_lock:
        excel_path = _state.get("excel_path", "")

    if not excel_path or not Path(excel_path).exists():
        abort(404, description="No Excel file available. Run a scrape first.")

    return send_file(
        excel_path,
        as_attachment=True,
        download_name=Path(excel_path).name,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.route("/download/csv")
def download_csv():
    """Stream the most recently generated CSV file to the browser."""
    with _state_lock:
        csv_path = _state.get("csv_path", "")

    if not csv_path or not Path(csv_path).exists():
        abort(404, description="No CSV file available. Run a scrape first.")

    return send_file(
        csv_path,
        as_attachment=True,
        download_name=Path(csv_path).name,
        mimetype="text/csv",
    )


@app.route("/reset", methods=["POST"])
def reset():
    """Reset state so a fresh scrape can be started."""
    with _state_lock:
        _state.update(
            status="idle",
            progress=0,
            total=0,
            leads=[],
            message="",
            excel_path="",
            csv_path="",
        )
    return jsonify({"message": "Reset successful."})


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\n>>> Google Maps Lead Scraper is running!")
    print(f"    Port: {port}\n")
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
