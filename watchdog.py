import time
import pyperclip
import psutil
import ai_bridge  # <-- THE GLUE
import threading
from mascot_ui import MascotWidget

def scan_system():
    print("====================================")
    print(" [*] Net Immune Watchdog Active & AI Connected")
    print("====================================")
    
    last_clipboard_text = ""
    
    # BOTH agents must live inside this SINGLE background loop!
    while True:
        try:
            # ------------------------------------------------
            # 1. THE CLIPBOARD AGENT & AI BRIDGE
            # ------------------------------------------------
            current_clipboard = pyperclip.paste()
            if current_clipboard != last_clipboard_text and current_clipboard.strip() != "":
                print(f"\n[ALERT] Intercepted new clipboard data.")
                verdict = ai_bridge.analyze_intent(current_clipboard)
                print(f">>> Llama-3 Analysis: {verdict}")
                last_clipboard_text = current_clipboard
            
            # ------------------------------------------------
            # 2. THE PSUTIL WATCHDOG 
            # ------------------------------------------------
            print(".", end=" ", flush=True)  # A little dot to show the process is running
            
            # (Training check) Let's see if Notepad is running
            for process in psutil.process_iter(['name']):
                if process.info['name'] == "Notepad.exe" or process.info['name'] == "notepad.exe":
                    print("\n[INFO] User just opened Notepad!")
            
            # ------------------------------------------------
            # 3. SAFETY VALVE
            # ------------------------------------------------
            time.sleep(2)
            
        except Exception as e:
            print(f"\n[ERROR] Watchdog encountered an issue: {e}")
            time.sleep(5)

# ==========================================
# THE EXECUTION BLOCK (The very end of the file)
# ==========================================
if __name__ == "__main__":
    
    # 1. Start the background thread (which now contains BOTH clipboard and psutil)
    agent_thread = threading.Thread(target=scan_system, daemon=True)
    agent_thread.start()
    
    # 2. Start the UI (The Wall)
    app = MascotWidget()
    app.run()
    
    # ABSOLUTELY NO CODE CAN GO DOWN HERE!