import pyperclip
import keyboard
import threading
import time
from plyer import notification

class ClipboardScanner:
    def __init__(self, ai_bridge):
        # Pass the AI bridge into the class so it can communicate with Groq
        self.ai = ai_bridge
        
        # Store the last copied text to prevent scanning the exact same thing twice
        self.previous_text = ""
        
        # Trigger 1: Bind the backtick key (`) to grab highlighted text
        # suppress=True prevents the backtick character from actually typing on the screen
        keyboard.add_hotkey('`', self.trigger_hotkey_scan, suppress=True)

    def trigger_hotkey_scan(self):
        """Fires when the user presses ` on highlighted text."""
        # We use a thread here so the UI doesn't freeze while waiting for the AI
        threading.Thread(target=self._hotkey_logic, daemon=True).start()

    def _hotkey_logic(self):
        """Secretly copies the highlighted text and scans it."""
        # 1. Simulate Ctrl+C to copy the highlighted text to the Windows clipboard
        keyboard.send('ctrl+c')
        
        # 2. Wait 200 milliseconds to give Windows time to update the clipboard memory
        time.sleep(0.2) 
        
        # 3. Proceed to check the clipboard
        self.check_clipboard()

    def check_passive_copy(self):
        """Trigger 2: This will be called in your main loop to catch normal Ctrl+C presses."""
        self.check_clipboard()

    def check_clipboard(self):
        """The core logic to verify text and send it to the AI."""
        try:
            current_text = pyperclip.paste()
            
            # Verify it is actual text and not a duplicate of the last scan
            if len(current_text) > 2 and current_text != self.previous_text:
                self.previous_text = current_text
                
                # Send to AI in the background
                threading.Thread(target=self.process_and_notify, args=(current_text,), daemon=True).start()
        
        except Exception as e:
            print(f"[X] Clipboard Agent Error: {e}")

    def process_and_notify(self, text):
        """Sends the text to Llama-3 and pushes the XAI result to a Windows Notification."""
        print(f"[*] Clipboard Agent: Scanning -> {text[:30]}...")
        
        # Open-ended prompt to encourage natural XAI explanations
        prompt = (f"Analyze this text for malicious intent")