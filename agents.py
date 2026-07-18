import pyperclip
import keyboard
import threading
import time
from plyer import notification
from ai_bridge import analyze_intent 
import psutil    # <--------  Agent 2 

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

class AppUsageMoniter:
    def __init__(self):
        #base line it is the safe app anything this app will moniterd.
        self.preloaded_safe_apps = [
            "explorer.exe", "chrome.exe", "Winword.exe", "excel.exe",
            "powershell.exe", "cmd.exe", "python.exe", "code.exe", "gtihub.exe", 
            "brave.exe", "vscode.exe"
        ]

        #memory storage to track the running application
        self.tracked_apps ={}

    def audit_running_apps(self):
        """ scanns active win process adn flags the unauthorized s\w trackingusage details"""
        current_running_exes = set()

        try:
            # grabs all active apocesses currently in the RAM
            for proc in psutil.process_iter(['name']):
                try: 
                    exe_name = proc.info['name'].lower()
                    if exe_name:
                        current_running_exes.add(exe_name)

                except(psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
            # analyze the process against our safety baseline
            for exe in current_running_exes:
                if exe not in self.preloaded_safe_apps:

                #if brand new excution  we havenot seen yet
                    if exe not in self.tracked_apps:
                        self.tracked_apps[exe] = {
                        "start_time": time.time(),
                        "count": 1
                    }
                    print(f"\n 🚨[App Monitor] ALERT : Unauthorized application dedected running --> {exe}")
            
            #check for apps that were closed so we can calculate their activity dueration
            closed_apps = []
            for tracked_exe, data in self.tracked_apps.items():
                if tracked_exe not in current_running_exes:
                    # application has stoped runnning ! calculate the time spent inside it
                    duration = round(time.time() - data["start_time"], 2)
                    print(f"\n📊 [App Monitor] LOG: {self.tracked_apps} closed. Run Count: {data["count"]} | Active Duration :{duration} seconds.")
                    closed_apps.append(tracked_exe)
            
            #remove closed apps from the active tracking memory
            for exe in closed_apps:
                del self.tracked_apps[exe]

        except Exception as e:
            print(f"[X] App Moniter Error:{e}")




# ==========================================
# THE ENGINE (This keeps the terminal alive)
# ==========================================
if __name__ == "__main__":
    clipboard_agent = ClipboardScanner()
    app_agent = AppUsageMoniter()

    try:
        while True:
            clipboard_agent.check_passive_copy()

            app_agent.audit_running_apps()

            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[!] Exiting Net Immune Agents......")