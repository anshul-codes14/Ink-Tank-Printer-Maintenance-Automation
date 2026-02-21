#!/usr/bin/env python3
import requests
import re
import json
import sys
from datetime import datetime, date
from pathlib import Path
import urllib3
import subprocess
import time
import platform

# ---------- BASE DIR & GLOBAL CONFIG ----------

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_DIR = Path(__file__).resolve().parent

PRINTER_IP = "192.168.1.116"
PRINTER_PASSWORD = "Brother@1571"
DAYS_THRESHOLD = 7

INFO_URL = f"https://{PRINTER_IP}/general/information.html?kind=item"
CHECK_QUALITY_URL = f"https://{PRINTER_IP}/general/checkprintquality.html"
LOGIN_URL = f"https://{PRINTER_IP}/home/status.html"
PASSWORD_FIELD_NAME = "B17f"

STATE_FILE = BASE_DIR / "Current_State.json"

# -------------------------------------------------

def login_if_needed(session: requests.Session):
    if PRINTER_PASSWORD is None:
        print("[DEBUG] No printer password configured, skipping login.")
        return
    payload = {PASSWORD_FIELD_NAME: PRINTER_PASSWORD, "loginurl": "/home/status.html"}
    print(f"[DEBUG] Logging in to printer at {LOGIN_URL} ...")
    resp = session.post(LOGIN_URL, data=payload, verify=False, timeout=5)
    resp.raise_for_status()
    print("[DEBUG] Login POST done.")

def get_total_pages(session: requests.Session) -> int:
    print(f"[DEBUG] Fetching info page: {INFO_URL}")
    resp = session.get(INFO_URL, verify=False, timeout=5)
    resp.raise_for_status()
    text = resp.text
    debug_file = BASE_DIR / "debug_info.html"
    debug_file.write_text(text, encoding="utf-8")
    print(f"[DEBUG] Saved info page HTML to {debug_file}")
    lower = text.lower()
    anchor = lower.rfind("total&#32;pages&#32;printed")
    segment = text if anchor == -1 else text[anchor:]
    m = re.search(r"Total[^0-9]{0,80}(\d+)[^0-9]{0,40}Page\(s\)", segment,
                  flags=re.IGNORECASE | re.DOTALL)
    if not m:
        raise RuntimeError("Could not find TOTAL page count in info page.")
    pages = int(m.group(1))
    print(f"[DEBUG] Parsed TOTAL pages = {pages}")
    return pages

def load_state():
    if not STATE_FILE.exists():
        print("[DEBUG] No state file yet.")
        return None
    try:
        with STATE_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        data["last_print_date"] = datetime.strptime(data["last_print_date"], "%Y-%m-%d").date()
        print(f"[DEBUG] Loaded state from {STATE_FILE}: {data}")
        return data
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        print(f"[WARN] State file corrupt or invalid ({e}). Resetting state.")
        return None

def save_state(last_counter: int, last_print_date: date):
    data = {"last_counter": last_counter, "last_print_date": last_print_date.strftime("%Y-%m-%d")}
    with STATE_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"[DEBUG] Saved state to {STATE_FILE}: {data}")

def trigger_check_print_quality(session: requests.Session):
    print(f"[DEBUG] Loading Check Print Quality page: {CHECK_QUALITY_URL}")
    resp = session.get(CHECK_QUALITY_URL, verify=False, timeout=5)
    resp.raise_for_status()
    html = resp.text
    def find_value(name, default=None):
        m = re.search(rf'name="{name}"\s+value="([^"]*)"', html, flags=re.IGNORECASE | re.DOTALL)
        return m.group(1) if m else default
    pageid = find_value("pageid", "18")
    csrf = find_value("CSRFToken")
    post_rej = find_value("postif_registration_reject", "1")
    b1f9 = find_value("B1f9", "0")
    if csrf is None:
        raise RuntimeError("Could not find CSRFToken on checkprintquality page.")
    payload = {"pageid": pageid, "CSRFToken": csrf,
               "postif_registration_reject": post_rej, "B1f9": b1f9}
    print(f"[DEBUG] POSTing to trigger print with payload: {payload}")
    resp2 = session.post(CHECK_QUALITY_URL, data=payload, verify=False, timeout=5)
    resp2.raise_for_status()
    print("[INFO] Triggered Check Print Quality print via web UI.")

def show_status():
    state = load_state()
    if state is None:
        print("[STATUS] No history yet — first run will initialize.")
        return
    last_date = state["last_print_date"]
    last_counter = state["last_counter"]
    print("========== Printer Status ==========")
    print(f"Last print date: {last_date}")
    print(f"Last total pages logged: {last_counter}")
    today = date.today()
    days_since = (today - last_date).days
    print(f"Days since last print: {days_since}")
    print("====================================")

def notify_macos(title, message):
    try:
        subprocess.run(["osascript", "-e",
                        f'display notification "{message}" with title "{title}"'])
    except Exception as e:
        print(f"[WARN] Could not show macOS notification: {e}")

def main():
    today = date.today()
    test_mode = "--test" in sys.argv
    status_mode = "--status" in sys.argv
    if status_mode:
        show_status()
        return

    print("========== Brother DCP-T530DW Watchdog ==========")
    print(f"[INFO] Today: {today} | Test mode: {test_mode}")

    state = load_state()

    try:
        with requests.Session() as s:
            login_if_needed(s)
            total_pages = get_total_pages(s)
    except requests.RequestException as e:
        print(f"[ERROR] Could not reach printer ({e}).")
        # Offline protection logic
        if state is not None:
            last_print_date = state["last_print_date"]
            days_since = (date.today() - last_print_date).days
            if days_since >= DAYS_THRESHOLD:
                notify_macos("Printer Watchdog",
                             f"Printer unreachable. Maintenance overdue by {days_since} days.")
                print("[WARN] Maintenance overdue but printer unreachable.")
            else:
                print("[INFO] Printer offline, but maintenance not yet due.")
        return

    print(f"[INFO] Total pages reported by printer: {total_pages}")

    if state is None:
        last_counter = total_pages
        last_print_date = today
        save_state(last_counter, last_print_date)
        print("[INFO] First run. State initialized.")
    else:
        last_counter = state["last_counter"]
        last_print_date = state["last_print_date"]

    print(f"[INFO] Last counter: {last_counter}, last_print_date: {last_print_date}")

    if total_pages > last_counter:
        print("[INFO] New prints detected. Updating last print date.")
        last_counter = total_pages
        last_print_date = today

    days_since = (today - last_print_date).days
    print(f"[INFO] Days since last print: {days_since}")

    should_print = False
    if test_mode:
        print("[TEST] Forcing maintenance print.")
        should_print = True
    elif days_since >= DAYS_THRESHOLD:
        print(f"[INFO] No prints for {days_since} days (>= {DAYS_THRESHOLD}). Maintenance needed.")
        should_print = True

    if should_print:
        print("[ACTION] Triggering Check Print Quality print command...")
        try:
            trigger_check_print_quality(s)
            print("[INFO] Check Print Quality initiated successfully.")
            notify_macos("Printer Watchdog", "Maintenance print sent to Brother DCP-T530DW")
            print("[DEBUG] Waiting for printer to update page count...")
            total_pages_after = last_counter  # default fallback
            for attempt in range(5):
                time.sleep(5)  # wait 5 seconds
                try:
                    new_count = get_total_pages(s)
                    print(f"[DEBUG] Attempt {attempt+1}: Page count = {new_count}")
                    if new_count > last_counter:
                        total_pages_after = new_count
                        break
                except Exception as e:
                    print(f"[WARN] Failed to fetch page count on attempt {attempt+1}: {e}")       
            last_counter = total_pages_after
            last_print_date = today
        except Exception as e:
            print(f"[ERROR] Failed to run Check Print Quality print: {e}")
            notify_macos("Printer Watchdog", "Maintenance attempt failed — check printer")
    print("[DEBUG] Entering enhanced logging block...")

    # ---------- Enhanced Logging ----------
    try:
        detailed_log = BASE_DIR / "Maintenance.log"
        page_before = "N/A"
        if state and isinstance(state, dict):
            page_before = state.get("last_counter", "N/A")

        with detailed_log.open("a", encoding="utf-8") as log:
            log.write(f"[{datetime.now()}] Ran on {platform.node()}\n")
            log.write(f"Maintenance Triggered: {should_print}\n")
            log.write(f"Page Count Before: {page_before}\n")
            log.write(f"Page Count After: {last_counter}\n")

            if should_print:
                try:
                    if isinstance(page_before, int) and last_counter > page_before:
                        log.write("Maintenance Status: ✅ DONE (Page printed)\n")
                    else:
                        log.write("Maintenance Status: ⚠️ TRIGGERED BUT NO PAGE PRINTED\n")
                except Exception as e:
                    log.write(f"Maintenance Status: ⚠️ UNKNOWN (Comparison failed: {e})\n")
            else:
                log.write("Maintenance Status: ❌ NOT TRIGGERED\n")

            log.write("-" * 50 + "\n")
    except Exception as e:
        print(f"[WARN] Could not write to detailed log: {e}")

    save_state(last_counter, last_print_date)
    
    print("[INFO] Done.")
    print("===============================================")

if __name__ == "__main__":
    main()
