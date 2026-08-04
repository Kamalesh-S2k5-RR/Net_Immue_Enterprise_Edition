import pyperclip
import keyboard
import threading
import time
from plyer import notification
from ai_bridge import analyze_intent 
import psutil    # <--------  Agent 2 
import time
import os
import json
import pygetwindow as gw
"""

# We bring back pygetwindow from your V1 architecture to track the screen!
try:
    import pygetwindow as gw
except ImportError:
    gw = None
"""
class ClipboardScanner:
    def __init__(self):

       # THE FIX: Memorize the old clipboard history on startup so we completely ignore it.
        # It will now ONLY trigger when you copy something brand new.
        self.previous_text = pyperclip.paste()
        
        # Trigger 1: Bind the backtick key (`) to grab highlighted text
        keyboard.add_hotkey('`', self.trigger_hotkey_scan, suppress=True)
        print("[*] Clipboard Agent Initialized. Waiting for ` hotkey or Ctrl+C...")

    def trigger_hotkey_scan(self):
        """Fires when the user presses ` on highlighted text."""
        threading.Thread(target=self._hotkey_logic, daemon=True).start()

    def _hotkey_logic(self):
        """Secretly copies the highlighted text and scans it."""
        keyboard.send('ctrl+c')
        time.sleep(0.2) 
        self.check_clipboard()

    def check_passive_copy(self):
        """Trigger 2: This is called by the main loop below to catch normal Ctrl+C presses."""
        self.check_clipboard()

    def check_clipboard(self):
        """The core logic to verify text and send it to the AI."""
        try:
            current_text = pyperclip.paste()
            
            # Verify it is actual text and not a duplicate
            if len(current_text) > 2 and current_text != self.previous_text:
                self.previous_text = current_text
                
                # Send to AI in the background
                threading.Thread(target=self.process_and_notify, args=(current_text,), daemon=True).start()
        
        except Exception as e:
            print(f"[X] Clipboard Agent Error: {e}")

    def process_and_notify(self, text):
        """Sends the text to Llama-3 and pushes the XAI result to a Windows Notification."""
        print(f"\n[*] Clipboard Agent: Scanning -> {text[:30]}...")
        
        try:
            # 2. Call YOUR specific function from ai_bridge.py
            ai_explanation = analyze_intent(text)
            
            # Slice the message to prevent Windows notification crashes
            safe_message = ai_explanation[:250] + "..." if len(ai_explanation) > 250 else ai_explanation
            
            # Push the Windows Toast Notification
            notification.notify(
                title="Net Immune Analysis",
                message=safe_message,
                app_name="Net Immune",
                timeout=7 
            )
            print(f"[+] AI Verdict: {ai_explanation}")
            
        except Exception as e:
            print(f"[X] Notification or AI Error: {e}")

class AppUsageMonitor:
    def __init__(self):
        # Tell the terminal if we successfully booted or if the library is missing
        if not gw:
            print("\n[X] App Monitor Error: 'pygetwindow' is missing!")
            print("    -> Fix: Open terminal and run: pip install pygetwindow")
        else:
            print("[*] Display Monitor Initialized. Watching for unauthorized windows...")

        # --- CLEAN CODE: Directly load safe apps from config.json ---
        with open("safe_apps.json", "r") as file:
            config_data = json.load(file)
            # Grab the list and convert all to lowercase
            self.preloaded_safe_apps = [app.lower() for app in config_data.get("safe_apps", [])]
            print(f"[*] Loaded {len(self.preloaded_safe_apps)} safe apps from safe_apps.json")
        
        # Memory to track unauthorized windows: {"Title": {"count": X, "duration": Y}}
        self.tracked_apps = {}
        
        # State machine to remember what we were just looking at
        self.current_window = ""
        self.current_window_start_time = 0

    def audit_active_window(self):
        """Scans the active foreground window. Flags and tracks time for unauthorized apps."""
        if not gw:
            return # Skip if the pygetwindow library isn't available

        try:
            # 1. Grab exactly what the user is currently looking at
            raw_title = gw.getActiveWindowTitle()
            
            if not raw_title:
                return # Skip if clicking the desktop or an empty taskbar
                
            active_title = raw_title.strip()
            
            # 2. Did the screen change? Did the user click a new app?
            if active_title != self.current_window:
                
                # --- A. HANDLE THE OLD WINDOW CLOSING/LOSING FOCUS ---
                if self.current_window in self.tracked_apps:
                    # Calculate exactly how many seconds they spent looking at it
                    time_spent = round(time.time() - self.current_window_start_time, 2)
                    self.tracked_apps[self.current_window]["duration"] += time_spent
                    
                    stats = self.tracked_apps[self.current_window]
                    print(f"\n📊 [Admin Alert] Unauthorized App Focus Lost:")
                    print(f"    -> App: {self.current_window}")
                    print(f"    -> Opened: {stats['count']} times")
                    print(f"    -> Total Time Used: {round(stats['duration'], 2)} seconds")
                
                # --- B. HANDLE THE NEW WINDOW OPENING/GAINING FOCUS ---
                is_safe = False
                lower_title = active_title.lower()
                
                # Check if the new window matches our safe list
                for safe_app in self.preloaded_safe_apps:
                    if safe_app in lower_title:
                        is_safe = True
                        break
                        
                if not is_safe:
                    # If this is the FIRST time they opened this unauthorized app
                    if active_title not in self.tracked_apps:
                        self.tracked_apps[active_title] = {"count": 0, "duration": 0.0}
                        print(f"\n🚨 [App Monitor] ALERT: Unauthorized window active -> {active_title}")
                        
                    # Increment the open count and start the stopwatch
                    self.tracked_apps[active_title]["count"] += 1
                    self.current_window_start_time = time.time()
                
                # Update our state machine so we know what is currently on screen
                self.current_window = active_title
                
        except Exception as e:
            print(f"[X] Display Monitor Error: {e}")

class USBScanner:
    def __init__(self):
        # 1. High risk file extinctions 
        self.risk_extensions = ['.bat', '.ps1', '.vbs', '.exe', '.cmd', '.lnk', '.inf', '.scr']

        # 2. track currently mounted ddrivers 
        self.known_drives = set(self._get_current_drivers())

        # in memory storage for currentlu quarantined files on a drive 
        # format of the quarantine is [ ("E:\\folder\\miner.bat", "E:\\folder\\miner.bat.quarantine") ]
        self.quarantined_drivers = {}

        print("[*] USB Scanner Initilized. monitering for removable drivers...")

    def _get_current_drivers(self):
        drives = []
        try:
            for part in psutil.disk_partitions(all=False):
                drives.append(part.mountpoint)
        except Exception:
            pass
        return drives

    def audit_usb_mounts(self):
        # moniters for newly plugged in usb
        current_drives = set(self._get_current_drivers())

        # check if new drive letter appear
        new_drives = current_drives - self.known_drives

        for drive in new_drives:
            print(f"\n 🔌 [USB SCANNER] New storeage device detected at mount point --> {drive}") 
            # run the deep scan in the seperate bg threat so pc dosnot freeze
            threading.Thread(target=self.inspect_drive, args=(drive,), daemon=True).start()

        # update known dtive state
        self.known_drives = current_drives

    def inspect_drive(self, drive_path):
        # recursively scans everu sub folder on usb drive
        print(f"🔍 [USB SCANNER] Initiating deep recursive travesal on {drive_path}...")

        suspicious_mainfest = []
        full_file_map = []      # holds absolute path for quarantine action

        try:
            # 1. LAYER 1: os.walk digs into deep nested folders
            for root, dirs, files in os.walk(drive_path):
                for file in files:
                    full_path = os.path.join(root, file)
                    ext = os.path.splitext(file)[1].lower()

                    # 2. LAYER 2: filter high risk execution files and autoruns
                    if ext in self.risk_extensions or 'autoruns' in file.lower():
                        relative_path = os.path.relpath(full_path, drive_path)
                        suspicious_mainfest.append(relative_path)
                        full_file_map.append(full_path)

            # if no high risk files exits anywhere on teh drive 
            if not suspicious_mainfest:
                print(f"🟢 [USB SCANNER] {drive_path} is CLEAN. no exexutable threats found. ")
                notification.notify(
                    title = "Net Immune: USB Safe", 
                    message = f"Drive {drive_path} scanned and verified secure.",
                    app_name = "Net Immune",
                    timeout = 4
                )
                return

            # 3. LAYER 3: Send file manifest map to llama-3 via ai bridge 
            print(f"🧠 [USB SCANNER] handling {len(suspicious_mainfest)} flaged items to llama-3.....")

            prompt = f"""
           Analyze this USB storage file manifest for malware, autorun scripts, or hidden payload drop vectors:
            
            File Tree Manifest:
            {suspicious_mainfest}
            
            Determine if this drive is Safe or Suspicious.
            If suspicious, start your response with "ACTION: QUARANTINE" followed by an XAI explanation.
            Otherwise, start with "ACTION: SAFE" followed by an explanation.
            """

            ai_verdict = analyze_intent(prompt)

            if "ACTION: QUARANTINE" in ai_verdict.upper():
                print(f"\n 🚨 [USB SCANNER] THREAT DETECTED ON {drive_path}!")
                print(f"    --> AI XAI EXPLANATION :{ai_verdict}")

                # Executive querantine action
                self.quarantined_drivers(drive_path, full_file_map, ai_verdict)
            else:
                print(f"🟢 [USB SCANNER] {drive_path} verified safe by AI.")

        except Exception as e:
            print(f"[X] USB Scan Error: {e}")

    def quarantine_drive(self, drive_path, high_risk_files, ai_explanation):
        """Locks down the drive by neutralizing file extensions."""
        quarantined_records = []
        
        for file_path in high_risk_files:
            try:
                quarantined_path = file_path + ".quarantine"
                # Rename the file so Windows cannot execute it
                os.rename(file_path, quarantined_path)
                quarantined_records.append((file_path, quarantined_path))
            except Exception as e:
                print(f"[X] Failed to quarantine {file_path}: {e}")

        # FIX 1: Ensure square brackets [] are used for dictionary indexing
        self.quarantined_drives[drive_path] = quarantined_records

        # FIX 2: Wrapped in try/except so notification issues never crash the agent
        try:
            notification.notify(
                title="⚠️ Net Immune: USB Quarantined!",
                message=f"Threat detected on {drive_path}. Executables neutralized.",
                app_name="Net Immune",
                timeout=8
            )
        except Exception as notify_err:
            print(f"[!] Notification Toast Error: {notify_err}")
        
        print(f"\n🔒 [QUARANTINE ACTIVE] {len(quarantined_records)} files neutralized on {drive_path}.")
        print("    -> Type 'revoke' in terminal to stay safe, or 'go_on' to override at your own risk.")
        
    def resolve_quarantine(self, drive_path, action):
        """User Decision Handler: Revoke vs Go On."""
        if drive_path not in self.quarantined_drives:
            print("[!] No active quarantine found for this drive.")
            return

        records = self.quarantined_drives[drive_path]

        if action == "revoke":
            # Clean Option: Delete neutralized files or leave them locked
            print(f"🛡️ [USB Scanner] Revoking drive access. Removing threats from {drive_path}...")
            for original, locked in records:
                try:
                    if os.path.exists(locked):
                        os.remove(locked) # Delete the neutralized payload
                except Exception as e:
                    print(f"[X] Error removing threat: {e}")
                    
            del self.quarantined_drives[drive_path]
            print(f"✅ [USB Scanner] Drive {drive_path} cleaned and safe.")

        elif action == "go_on":
            # Risk Override Option: Restore original file extensions
            print(f"⚠️ [USB Scanner] OVERRIDE ACCEPTED. Restoring files on {drive_path}...")
            for original, locked in records:
                try:
                    if os.path.exists(locked):
                        os.rename(locked, original) # Restore original extension
                except Exception as e:
                    print(f"[X] Error restoring file: {e}")
                    
            del self.quarantined_drives[drive_path]
            print(f"🔓 [USB Scanner] Drive {drive_path} unlocked by user request.")



        

# ==========================================
# THE ENGINE (This keeps the terminal alive)
# ==========================================
if __name__ == "__main__":
    # Initialize the agents
    clipboard_agent = ClipboardScanner()
    app_agent = AppUsageMonitor()
    usb_agent = USBScanner()

    print("\n 🚀 Netimmune Enterprise agents Activate @ wateching system .....\n")
    
    try:
        while True:
            clipboard_agent.check_passive_copy()
            
            # Watch the active screen!
            app_agent.audit_active_window()

            usb_agent.audit_usb_mounts()
            
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n[!] Exiting Net Immune Agents...")