import pyperclip
import keyboard
import threading
import time         # <------ AGENT 1,2,3,4
from plyer import notification          # <----- AGENT 1,2,3,4
from ai_bridge import analyze_intent    # <----- AGENT 1,2,3,4
import psutil    # <--------  Agent 2 
import time
import os
import json
import pygetwindow as gw
import subprocess
import tkinter as tk
from tkinter import messagebox
import re           # <-- AGENT 4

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
        # 1. High risk file extensions (added .quarantine to catch existing neutralized files)
        self.risk_extensions = ['.bat', '.ps1', '.vbs', '.exe', '.cmd', '.lnk', '.inf', '.scr', '.quarantine']

        # 2. Track currently mounted drives
        self.known_drives = set(self._get_current_drivers())

        # In-memory storage for quarantined files
        self.quarantined_drives = {}

        print("[*] USB Scanner Initialized. Monitoring for removable drives...")

    def _get_current_drivers(self):
        drives = []
        try:
            for part in psutil.disk_partitions(all=False):
                drives.append(part.mountpoint)
        except Exception:
            pass
        return drives

    def audit_usb_mounts(self):
        current_drives = set(self._get_current_drivers())
        new_drives = current_drives - self.known_drives

        for drive in new_drives:
            print(f"\n🔌 [USB SCANNER] New storage device detected at mount point --> {drive}") 
            threading.Thread(target=self.inspect_drive, args=(drive,), daemon=True).start()

        self.known_drives = current_drives

    def inspect_drive(self, drive_path):
        print(f"🔍 [USB SCANNER] Initiating deep recursive traversal on {drive_path}...")

        suspicious_mainfest = []
        full_file_map = []      

        try:
            # 1. LAYER 1: os.walk digs into deep nested folders
            for root, dirs, files in os.walk(drive_path):
                for file in files:
                    full_path = os.path.join(root, file)
                    ext = os.path.splitext(file)[1].lower()

                    # 2. LAYER 2: Filter high risk execution files, autoruns, or existing .quarantine files
                    if ext in self.risk_extensions or file.endswith('.quarantine') or 'autorun' in file.lower():
                        relative_path = os.path.relpath(full_path, drive_path)
                        suspicious_mainfest.append(relative_path)
                        full_file_map.append(full_path)

            # If no high risk files exist anywhere on the drive 
            if not suspicious_mainfest:
                print(f"🟢 [USB SCANNER] {drive_path} is CLEAN. No executable threats found.")
                try:
                    notification.notify(
                        title="Net Immune: USB Safe", 
                        message=f"Drive {drive_path} scanned and verified secure.",
                        app_name="Net Immune",
                        timeout=4
                    )
                except Exception:
                    pass
                return

            # 3. LAYER 3: Send file manifest map to Llama-3 via ai bridge
            print(f"🧠 [USB SCANNER] Handling {len(suspicious_mainfest)} flagged items to Llama-3...")

            prompt = f"""
            You are Net Immune's Enterprise EDR Threat Detection Engine.
            Analyze this USB storage file manifest for malware, cracks, keygens, autorun scripts, or quarantined payload drop vectors:

            File Tree Manifest:
            {suspicious_mainfest}

            STRICT SECURITY RULES:
            1. ANY keygen, crack, bypass, .vbs script, .bat file, or files marked .quarantine MUST be treated as a HIGH SECURITY THREAT.
            2. If ANY file looks suspicious or contains active/isolated threats, start your response with exact text:
               "ACTION: QUARANTINE" followed by an XAI explanation.
            3. ONLY if ALL files are verified safe standard software, start with:
               "ACTION: SAFE" followed by an explanation.
            """

            ai_verdict = analyze_intent(prompt)

            if "QUARANTINE" in ai_verdict.upper():
                print(f"\n🚨 [USB SCANNER] THREAT DETECTED ON {drive_path}!")
                print(f"    --> AI XAI EXPLANATION: {ai_verdict}")

                # Execute physical pop-up and quarantine action
                self.quarantine_drive(drive_path, full_file_map, ai_verdict)
            else:
                print(f"🟢 [USB SCANNER] {drive_path} verified safe by AI.")

        except Exception as e:
            print(f"[X] USB Scan Error: {e}")

    def quarantine_drive(self, drive_path, high_risk_files, ai_explanation):
        """Locks down the drive and spawns a physical Windows pop-up for the user."""
        quarantined_records = []

        for file_path in high_risk_files:
            try:
                # Avoid appending .quarantine twice if it's already quarantined
                if not file_path.endswith('.quarantine'):
                    quarantined_path = file_path + ".quarantine"
                    os.rename(file_path, quarantined_path)
                    quarantined_records.append((file_path, quarantined_path))
                else:
                    quarantined_records.append((file_path.replace('.quarantine', ''), file_path))
            except Exception as e:
                print(f"[X] Failed to quarantine {file_path}: {e}")

        self.quarantined_drives[drive_path] = quarantined_records

        print(f"\n🔒 [QUARANTINE ACTIVE] Threat files isolated on {drive_path}. Spawning pop-up...")

        # Spawn top-most physical GUI message box
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)

        msg = f"🚨 THREAT DETECTED ON USB: {drive_path}\n\nAI Verdict: {ai_explanation[:200]}...\n\nDo you want Net Immune to forcefully EJECT this drive to protect your system?\n\nClick YES to Eject.\nClick NO to Ignore."

        user_clicked_yes = messagebox.askyesno("Net Immune - USB Threat", msg, parent=root)

        if user_clicked_yes:
            self.resolve_quarantine(drive_path, "revoke")
        else:
            self.resolve_quarantine(drive_path, "go_on")

        root.destroy()

    def resolve_quarantine(self, drive_path, action):
        """Executes the user's physical button choice."""
        if drive_path not in self.quarantined_drives:
            return

        records = self.quarantined_drives[drive_path]

        if action == "revoke":
            print(f"🛡️ [USB Scanner] REVOKE CLICKED. Ejecting {drive_path}...")

            drive_letter = drive_path.replace("\\", "")
            ps_command = f'$Eject = New-Object -comObject Shell.Application; $Eject.Namespace(17).ParseName("{drive_letter}").InvokeVerb("Eject")'
            subprocess.run(["powershell", "-Command", ps_command], capture_output=True)

            del self.quarantined_drives[drive_path]

            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            messagebox.showinfo("System Secured", f"Drive {drive_path} has been forcefully ejected.\n\nYou may now remove the physical USB safely.")
            root.destroy()

            print(f"✅ [USB Scanner] {drive_path} hardware safely ejected.")

        elif action == "go_on":
            print(f"⚠️ [USB Scanner] IGNORE CLICKED. Restoring files on {drive_path}...")
            for original, locked in records:
                try:
                    if os.path.exists(locked):
                        os.rename(locked, original)
                except Exception as e:
                    print(f"[X] Error restoring file: {e}")

            del self.quarantined_drives[drive_path]
            print(f"🔓 [USB Scanner] {drive_path} unlocked. User assumed risk.")


class ActiveWebMonitor:
    def  __init__(self):
        self.web_cache = {}

        # Stability tracking variables
        self.current_stable_title = ""
        self.stable_title_timer = 0
        self.last_window_title = ""
        
        # Target applications and ignored states
        self.browsers = ["chrome", "brave", "edge", "firefox", "opera"]
        self.ignored_tabs = ["new tab", "start page", "untitled"]

        if not gw:
            print("\n[X] Web Monitor Error: 'pygetwindow' is missing!")
        else:
            print("[*] Web Monitor Initialized. Watching browser tabs...")

    def audit_web_activity(self):
        """Called continuously by the main while loop to check the current screen."""
        if not gw:
            return

        try:
            raw_title = gw.getActiveWindowTitle()
            if not raw_title:
                return

            # Clean notification counters from the title (e.g., "(2) GitHub")
            active_title = re.sub(r'^\(\d+\)\s*', '', raw_title)
            lower_title = active_title.lower()

            # Verify it is a browser and not an empty tab
            is_browser = any(b in lower_title for b in self.browsers)
            is_ignored = any(i in lower_title for i in self.ignored_tabs)

            if is_browser and not is_ignored:
                # Timer logic: Wait to see if the user stays on the page
                if active_title == self.current_stable_title:
                    self.stable_title_timer += 1
                else:
                    self.current_stable_title = active_title
                    self.stable_title_timer = 0

                # Trigger scan ONLY if they sit on the new page for 4 ticks
                if self.stable_title_timer == 4 and active_title != self.last_window_title:
                    threading.Thread(target=self.process_web_title, args=(active_title,), daemon=True).start()
                    self.last_window_title = active_title

        except Exception as e:
            print(f"[X] Web Monitor Error: {e}")

    def process_web_title(self, active_title):
        """Handles the caching, AI scanning, and force-closing logic."""
        
        # 1. Check if we already scanned this site today
        if active_title in self.web_cache:
            res = self.web_cache[active_title]
            
            # If it was marked as a threat previously, kill it immediately without calling AI
            if "SAFE" not in res.upper() and "ERROR" not in res.upper():
                print(f"\n🚨 [WEB KILLER] Blocked re-visit to malicious site: {active_title[:30]}...")
                keyboard.send('ctrl+w')
                self._send_notification("🛡️ Threat Tab Terminated", f"Force-closed a known malicious site:\n{active_title[:40]}")
            return

        # 2. If it is a new site, analyze it
        print(f"\n🌐 [WEB MONITOR] Checking site: {active_title[:40]}...")
        
        # Inject the v1 prompt rules specifically for web scanning
        prompt = f"""
        Analyze this active window title. Is the user on a dangerous, cracked, phishing, torrent, or illegal software site?
        Window Title: {active_title}
        Categorize exactly: [SAFE] or [UNSAFE_WEB]. Format exactly: [TAG] Reason.
        """
        
        try:
            ai_verdict = analyze_intent(prompt, agent_type="web")
        except Exception as e:
            ai_verdict = f"[ERROR] AI failed: {e}"

        # Save to memory cache
        self.web_cache[active_title] = ai_verdict

        # 3. Execute Actions based on AI Verdict
        # Optional: Print the raw AI verdict to the terminal so you can see exactly what it said!
        print(f"   -> AI Response: {ai_verdict.strip()}")

        if "ERROR" in ai_verdict.upper():
            print(f"⚠️ [WEB MONITOR] AI Error: {ai_verdict}")
            
        # THE FIX: Explicitly check for UNSAFE instead of checking if SAFE is missing
        elif "UNSAFE" in ai_verdict.upper():
            print(f"🚨 [WEB KILLER] Malicious site detected! Executing ctrl+w on: {active_title[:30]}")
            keyboard.send('ctrl+w')
            
            # Clean up the message for the Windows pop-up
            clean_msg = ai_verdict.split("] ")[-1] if "] " in ai_verdict else ai_verdict
            self._send_notification("🚨 Malicious Site Terminated!", f"Net Immune force-closed the tab.\nReason: {clean_msg[:150]}")
            
        else:
            print(f"✅ [WEB MONITOR] Site verified safe.")

    def _send_notification(self, title, message):
        """Pushes a local Windows pop-up."""
        try:
            notification.notify(
                title=title,
                message=message,
                app_name="Net Immune",
                timeout=5
            )
        except Exception:
            pass


class DownloadMonitor:
    def __init__(self):
      # Locate the universal Windows Downloads folder automatically
        self.downloads_folder = os.path.join(os.path.expanduser('~'), 'Downloads')
        
        try:
            # Take a snapshot of everything currently in the folder so we don't scan old files
            self.known_downloads = set(os.listdir(self.downloads_folder))
        except Exception as e:
            print(f"[X] Could not access Downloads folder: {e}")
            self.known_downloads = set()
            
        print(f"[*] Download Monitor Initialized. Watching EXACTLY: {self.downloads_folder}...")

    def audit_downloads(self):
        """Called continuously by the main while loop to check for new drops."""
        try:
            current_downloads = set(os.listdir(self.downloads_folder))
            new_files = current_downloads - self.known_downloads
            
            for new_file in new_files:
                # Ignore active browser downloads and already quarantined files
                if new_file.endswith(('.tmp', '.crdownload', '.quarantine')):
                    self.known_downloads.add(new_file)
                    continue
                    
                print(f"\n📥 [DOWNLOAD MONITOR] New file dropped: {new_file}")
                
                # Push the heavy scanning to a background thread so the whole app doesn't freeze
                threading.Thread(target=self.process_file, args=(new_file,), daemon=True).start()
                
                # Mark it as known so we don't scan it twice
                self.known_downloads.add(new_file)
                
        except Exception:
            pass

    def process_file(self, filename):
        full_path = os.path.join(self.downloads_folder, filename)
        
        try:
            # Give Windows/Browser 1 second to release the file lock
            time.sleep(1.5) 
            
            file_size_mb = os.path.getsize(full_path) / (1024 * 1024)
            
            # If it's a massive file (like a 60GB game), don't read the code, just scan the name
            if file_size_mb > 15.0:
                content_peek = f"[File too large ({round(file_size_mb, 1)} MB). Analyzed filename only.]"
            else:
                # Grab the first 2048 bytes of the file to check headers for hidden malware
                with open(full_path, 'rb') as f:
                    content_peek = f.read(2048).decode('utf-8', errors='ignore')
        except Exception as e:
            content_peek = "[Unreadable Binary or File Locked]"

        payload = f"Filename: {filename}\nInternal File Code/Headers: {content_peek}"
        print(f"[*] Sending {filename} data to llama-3 for analysis...")
        
        # Call AI Bridge with the new specific agent type
        ai_verdict = analyze_intent(payload, agent_type="download")
        
        print(f"   -> AI Response: {ai_verdict.strip()}")
        
        if "ERROR" in ai_verdict.upper():
            print(f"⚠️ [DOWNLOAD MONITOR] AI Error: {ai_verdict}")
        elif "UNSAFE" in ai_verdict.upper() or "MALWARE" in ai_verdict.upper():
            print(f"🚨 [DOWNLOAD KILLER] Malicious file intercepted!")
            self.quarantine_and_prompt(full_path, filename, ai_verdict)
        else:
            print(f"✅ [DOWNLOAD MONITOR] File verified safe.")

    def quarantine_and_prompt(self, full_path, filename, ai_explanation):
        """Locks the file and forces the user to make a physical security choice."""
        quarantine_path = full_path + ".quarantine"
        
        try:
            # 1. Neutralize the file immediately by changing its extension
            if os.path.exists(full_path):
                os.rename(full_path, quarantine_path)
                
            print(f"🔒 [QUARANTINE ACTIVE] {filename} isolated. Spawning UI Pop-up...")
            
            # Spawn top-most physical GUI message box
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            
            clean_msg = ai_explanation.split("] ")[-1] if "] " in ai_explanation else ai_explanation
            msg = f"🚨 MALICIOUS FILE CAUGHT: {filename}\n\nAI Verdict: {clean_msg[:200]}...\n\nDo you want to REVOKE and permanently delete this file? (Recommended)\n\nClick YES to Delete.\nClick NO to Run Anyway."
            
            user_clicked_yes = messagebox.askyesno("Net Immune - Threat Intercepted", msg, parent=root)
            
            if user_clicked_yes:
                if os.path.exists(quarantine_path):
                    os.remove(quarantine_path)
                print(f"✅ [DOWNLOAD MONITOR] {filename} destroyed.")
                messagebox.showinfo("System Secured", f"✅ {filename} was successfully deleted.\n\nYour PC is safe.", parent=root)
            else:
                # Secondary warning if they try to bypass security
                run_anyway = messagebox.askyesno(
                    "Net Immune - CRITICAL CAUTION",
                    f"⚠️ CRITICAL WARNING ⚠️\n\nYou are attempting to bypass security.\nThis file is highly likely to damage your PC, steal data, or install ransomware.\n\nAre you ABSOLUTELY sure you want to restore {filename}?\n\nClick YES to Run Anyway.\nClick NO to Cancel and Delete.",
                    parent=root
                )
                if run_anyway:
                    if os.path.exists(quarantine_path):
                        os.rename(quarantine_path, full_path)
                    print(f"⚠️ [DOWNLOAD MONITOR] Security bypassed. User forcefully restored {filename}.")
                else:
                    if os.path.exists(quarantine_path):
                        os.remove(quarantine_path)
                    print(f"✅ [DOWNLOAD MONITOR] {filename} destroyed.")
                    messagebox.showinfo("System Secured", f"✅ Smart choice.\n\n{filename} was successfully deleted.", parent=root)
            
            root.destroy()
        except Exception as e:
            print(f"[X] Failed to handle quarantined file: {e}")


class UIDropzoneScanner:
    def __init__(self):
        # Create a safe zone folder to store the scan logs
        self.watch_folder = "Threat_Dropzone"
        if not os.path.exists(self.watch_folder):
            os.makedirs(self.watch_folder)
        print(f"[*] UI Dropzone Backend Initialized. Ready to receive manual scans.")

    def scan_dropped_file(self, file_path):
        """This function receives the file, scans it, writes a detailed log, and returns the verdict."""
        clean_path = file_path.strip('{}')
        filename = os.path.basename(clean_path)
        print(f"\n📂 [UI DROPZONE] Initiating manual scan on: {filename}...")
        
        try:
            # 1. Read from the ORIGINAL file directly 
            try:
                file_size_mb = os.path.getsize(clean_path) / (1024 * 1024)
                if file_size_mb > 15.0:
                    content_peek = f"[File too large ({round(file_size_mb, 1)} MB). Analyzed filename only.]"
                else:
                    with open(clean_path, 'rb') as f:
                        content_peek = f.read(2048).decode('utf-8', errors='ignore')
            except Exception as e:
                content_peek = f"[Error Reading Original File: {e}]"
            
            # 2. Send payload to Llama-3 FIRST
            payload = f"Filename: {filename}\nInternal File Code/Headers: {content_peek}"
            print(f"[*] Sending manual scan data to llama-3...")
            ai_verdict = analyze_intent(payload, agent_type="manual_file")
            
            # Extract just the clean explanation
            clean_msg = ai_verdict.split("] ")[-1] if "] " in ai_verdict else ai_verdict
            
            # 3. Determine the final status and print to terminal
            if "ERROR" in ai_verdict.upper():
                status = "ERROR"
                print(f"⚠️ [UI DROPZONE] AI Error: {clean_msg}")
            elif "UNSAFE" in ai_verdict.upper() or "MALWARE" in ai_verdict.upper():
                status = "THREAT"
                print(f"🚨 [UI DROPZONE KILLER] Threat Detected in {filename}!")
                self._send_notification("🚨 Manual Scan Threat!", clean_msg)
            else:
                status = "SAFE"
                print(f"✅ [UI DROPZONE] {filename} is Safe.")
                self._send_notification("✅ File is Safe", clean_msg)

            # 4. NOW write the detailed receipt to the Dropzone folder
            marker_path = os.path.join(self.watch_folder, filename + ".scanned.txt")
            try:
                with open(marker_path, "w", encoding="utf-8") as marker_file:
                    marker_file.write(f"--- NET IMMUNE DETAILED SCAN LOG ---\n")
                    marker_file.write(f"File Name:     {filename}\n")
                    marker_file.write(f"Original Path: {clean_path}\n")
                    marker_file.write(f"Scanned On:    {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    marker_file.write(f"Verdict:       [{status}]\n")
                    marker_file.write(f"AI Analysis:   {clean_msg}\n")
            except Exception as log_error:
                print(f"[X] Could not write detailed log: {log_error}")
                
            # 5. Return BOTH the threat tag and the explanation back to mascot_ui.py
            return status, clean_msg
                
        except Exception as main_e:
            print(f"[X] System Error during manual scan: {main_e}")
            return "ERROR", str(main_e)

    def _send_notification(self, title, message):
        """Pushes a local Windows pop-up."""
        try:
            # Clean up the message for the Windows pop-up
            clean_msg = message.split("] ")[-1] if "] " in message else message
            
            notification.notify(
                title=title,
                message=clean_msg[:150],
                app_name="Net Immune",
                timeout=5
            )
        except Exception:
            pass

class ProcessWatchdog:
    def __init__(self):
        # We don't want to scan every single second (that would lag your PC). 
        # We will scan once every 30 ticks (approx 30 seconds).
        self.scan_interval = 30
        self.tick = 0
        print(f"[*] Process Watchdog Initialized. Monitoring CPU, RAM, and Network Activity...")

    def audit_system_health(self):
        """Called continuously by the main loop, but only executes every 30 seconds."""
        self.tick += 1
        if self.tick < self.scan_interval:
            return
            
        self.tick = 0 # Reset the timer
        
        # Push the heavy scanning to a background thread so the whole app doesn't freeze
        threading.Thread(target=self._scan_and_analyze, daemon=True).start()

    def _scan_and_analyze(self):
        try:
            suspicious_procs = []
            
            # 1. Grab the top processes currently eating the most CPU or RAM
            for p in sorted(psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']), key=lambda x: x.info['cpu_percent'] if x.info['cpu_percent'] else 0, reverse=True)[:5]:
                cpu_usage = p.info['cpu_percent']
                ram_mb = p.info['memory_info'].rss / (1024 * 1024)
                
                # Flag it if it uses more than 20% CPU or 500MB of RAM
                if cpu_usage > 20.0 or ram_mb > 500.0:
                    suspicious_procs.append(f"Name: {p.info['name']} | CPU: {cpu_usage}% | RAM: {ram_mb:.1f}MB")

            # 2. Grab a sample of ACTIVE outward-facing network connections
            net_conns = []
            for conn in psutil.net_connections(kind='inet'):
                if conn.status == 'ESTABLISHED' and conn.raddr:
                    net_conns.append(f"Port: {conn.laddr.port} -> Remote IP: {conn.raddr.ip}:{conn.raddr.port}")
                    if len(net_conns) >= 5: # Limit to 5 to avoid overloading the AI
                        break
            
            # If the system is quiet, do nothing
            if not suspicious_procs and not net_conns:
                return 

            # 3. Format the data and send it to the AI Bridge
            payload = "High Resource Processes:\n" + "\n".join(suspicious_procs) + "\n\nActive Network Connections:\n" + "\n".join(net_conns)
            
            ai_verdict = analyze_intent(payload, agent_type="process")
            clean_msg = ai_verdict.split("] ")[-1] if "] " in ai_verdict else ai_verdict
            
            # 4. Handle the Verdict
            if "UNSAFE" in ai_verdict.upper() or "MALWARE" in ai_verdict.upper():
                print(f"\n🚨 [PROCESS KILLER] Suspicious Background Activity Detected!")
                print(f"   -> AI Explanation: {clean_msg}")
                self._send_notification("🚨 Suspicious Process/Network Threat!", clean_msg)
            else:
                # We stay completely silent on [SAFE] verdicts so we don't spam your terminal every 30 seconds!
                pass 
                
        except Exception as e:
            pass # Fail silently so the background loop never crashes

    def _send_notification(self, title, message):
        """Pushes a local Windows pop-up."""
        try:
            notification.notify(
                title=title,
                message=message[:150],
                app_name="Net Immune",
                timeout=5
            )
        except Exception:
            pass


# ==========================================
# THE ENGINE (This keeps the terminal alive)
# ==========================================
if __name__ == "__main__":
    # Initialize the agents
    clipboard_agent = ClipboardScanner()
    app_agent = AppUsageMonitor()
    usb_agent = USBScanner()
    web_agent = ActiveWebMonitor()
    download_agent = DownloadMonitor()
    uidrop_agent = UIDropzoneScanner()
    process_agent = ProcessWatchdog()

    print("\n 🚀 Netimmune Enterprise agents Activate @ wateching system .....\n")
    
    try:
        while True:
            clipboard_agent.check_passive_copy()    
       
            app_agent.audit_active_window()

            usb_agent.audit_usb_mounts()

            # web_agent.audit_web_activity()    # < ------------- hey check this is the final if teh web agent is not working>________

            download_agent.audit_downloads()

            process_agent.audit_system_health()

            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n[!] Exiting Net Immune Agents...")