import pyperclip
import keyboard
import threading
import time
from plyer import notification

# 1. Correctly importing YOUR specific function from ai_bridge.py
from ai_bridge import analyze_intent 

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


# ==========================================
# THE ENGINE (This keeps the terminal alive)
# ==========================================
if __name__ == "__main__":
    # 1. Build the agent from the blueprint
    agent = ClipboardScanner()
    
    # 2. Create an infinite loop to keep the terminal open and actively monitor
    try:
        while True:
            # Tell the agent to check the clipboard every 1 second
            agent.check_passive_copy()
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n[!] Exiting Net Immune Agents...")