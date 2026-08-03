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
        self.risk_ext = ['.bat', '.ps1', '.vbs', '.exe', '.cmd', '.lnk', '.inf', '.scr']

        # 2. track currently mounted ddrivers 
        self.known_drives = set(self._get_current_drivers())

        # in memory storage for currentlu quarantined files on a drive 
        # format of the quarantine is [ ("E:\\folder\\miner.bat", "E:\\folder\\miner.bat.quarantine") ]
        self.quarantined_drivers = {}

        print("[*] USB Scanner Initilized. monitering for removable drivers...")

        

# ==========================================
# THE ENGINE (This keeps the terminal alive)
# ==========================================
if __name__ == "__main__":
    # Initialize the agents
    clipboard_agent = ClipboardScanner()
    app_agent = AppUsageMonitor()
    
    try:
        while True:
            clipboard_agent.check_passive_copy()
            
            # Watch the active screen!
            app_agent.audit_active_window()
            
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n[!] Exiting Net Immune Agents...")