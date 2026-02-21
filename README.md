# Brother-Inkprinter-Maintenance--7days
🖨 Brother DCP-T530DW Printer Watchdog
Windows Setup & Recovery Guide

📌 Project Purpose
This script:
	•	Monitors total printed pages from printer web UI
	•	Tracks last print date
	•	Automatically runs maintenance (Check Print Quality) if no printing happens for DAYS_THRESHOLD days (default 7)
	•	Logs every execution
	•	Sends system notification

📁 Folder Structure

brother_watchdog/
│
├── main.py
├── Current_state.json
├── debug_info.html
├── watchdog_run.log
└── requirements.txt
This folder is stored in:

I:\My Drive\brother_watchdog
(Google Drive → My Drive → brother_watchdog)

⚙ Requirements (After Fresh Windows Install)
1️⃣ Install Python 3.x Download from: https://www.python.org/downloads/
IMPORTANT: ✔ During install check “Add Python to PATH”

2️⃣ Verify installation:
Open Command Prompt:

py --version
or

python --version

3️⃣ Install dependencies:
Inside folder:

cd "I:\My Drive\brother_watchdog"

✅ requirements.txt
requests>=2.30.0
urllib3>=2.0.0
plyer>=2.0.0

Notes:
requests → needed to talk to the printer.
urllib3 → used by requests 
plyer → for cross-platform notifications (replaces Windows-only win10toast).


->> How to install from this requirements.txt

pip install -r requirements.txt

✅ This will install everything your script needs in one command.


🧠 Important Configuration Inside main.py
Check these values:

PRINTER_IP = "192.168.1.XX"
PRINTER_PASSWORD = "Printer_web_Password"
DAYS_THRESHOLD = 7
Update only if:
	•	Printer IP changes
	•	Password changes
	•	You want different maintenance interval

🔁 How Script Logic Works
	1.	Logs every run with timestamp + machine name
	2.	Logs into printer web UI
	3.	Fetches total pages printed
	4.	If counter increased → updates last_print_date
	5.	If no printing for 7 days → triggers maintenance print
	6.	Saves updated state into:    Current_state.json
	  

📜 Log Files
Maintenance.log
Tracks when script executed and from which machine
Example:



Current_state.json
Tracks:

{
  "last_counter": 428,
  "last_print_date": "2026-02-16"
}

🪟 Windows Task Scheduler Setup (FINAL WORKING CONFIG)
Open:

Task Scheduler
Click:

Create Task

🔹 1. General Tab
Name:

Printer Watchdog
Security options: ✔ Run only when user is logged on ✔ Run with highest privileges
Configure for: Windows 10 / Windows 11

🔹 2. Triggers Tab
Add these:
Trigger 1:
Begin the task: ✔ At log on Specific user Enabled ✔

Trigger 2:
Begin the task: ✔ On workstation unlock Enabled ✔

Trigger 3:
Begin the task: ✔ Daily Time: 9:00 AM (or preferred time) Enabled ✔

🔹 3. Actions Tab (VERY IMPORTANT)
Click New.
Action:

Start a program
Program/script:

C:\Users\anshu\AppData\Local\Programs\Python\Python313\python.exe
(Use your actual python.exe path)
To find:

where python

Add arguments:

"I:\My Drive\brother_watchdog\main.py"
⚠ MUST be inside quotes because of space in "My Drive"

Start in:

I:\My Drive\brother_watchdog
⚠ Do NOT leave this blank

🔹 4. Conditions Tab
Uncheck:
	•	Start the task only if computer is on AC power
	•	Start only if idle

🔹 5. Settings Tab
✔ Allow task to be run on demand ✔ Run task as soon as possible after scheduled start is missed (Optional) Restart on failure

🧪 Testing Procedure
After creating task:
	1	Right click task → Run
	2	Open:    watchdog_run.log
	3	  
	4	Confirm new timestamp entry added
To test maintenance trigger:
Manually edit:

Current_state.json
Set:

"last_print_date": "2026-02-01"
Then run task.
Printer should print maintenance page.

🛠 Common Errors & Fixes

❌ Error:

can't open file 'I:\My Drive\brother_watchdog\main.py'
✅ Fix:
Script path must be in quotes:

"I:\My Drive\brother_watchdog\main.py"

❌ Error:
Task runs but nothing happens
✅ Fix:
Make sure:
	•	"Start in" field is filled
	•	Python path is correct
	•	Google Drive is mounted
	•	You are logged in

❌ Error:
Permission denied
✅ Fix:
Do NOT run as SYSTEM Use: ✔ Run only when user is logged on

❌ Issue:
Script runs but no print
Possible causes:
	•	Printer offline
	•	Printer asleep
	•	Nozzle test not incrementing counter immediately
	•	Google Drive not synced yet

❌ Space in path problem
Correct:

py "I:\My Drive\brother_watchdog\main.py"
Incorrect:

py I:\My Drive\brother_watchdog\main.py

🖥 Multi-Laptop Logic
You are running this on:
	•	Mac (manual for now)
	•	Windows 10 Sony Vaio
	•	Windows 11 HP x360
Because state file is shared via Google Drive:
If two laptops open same day:
✔ First one may print ✔ Second one sees updated counter → will NOT print
System is safe.

🔒 Design Philosophy
	•	No locking mechanism
	•	No cloud database
	•	Simple JSON state
	•	Works offline
	•	Safe for multi-device

🔁 Recovery After Formatting Laptop
	1	Install Python
	2	Install requests
	3	Install Google Drive
	4	Sync My Drive
	5	Confirm folder exists:    I:\My Drive\brother_watchdog
	6	  
	7	Recreate Task Scheduler entry using this README
	8	Test
Total setup time: ~10 minutes

✅ Final Status
Your system now:
	•	Self-heals maintenance cycles
	•	Logs every execution
	•	Handles printer offline cases
	•	Handles multiple devices
	•	Safe against accidental double printing
	•	Auto-checks at logon / unlock / daily
