                            # < DAY 1 : TASK 1 - CREATING A CLIPBOARD AND PROCESSS MONITER >

import time
import pyperclip
import psutil
import ai_bridge  # <-- THE GLUE: We import your own custom file!

def scan_system():
    print("==================================================")
    print(" [*] Net Immune Watchdog Active & AI Connected")
    print("==================================================")
    
    last_clipboard_text = ""
    
    while True:
        try:
            current_clipboard = pyperclip.paste()
            
            if current_clipboard != last_clipboard_text and current_clipboard.strip() != "":
                print(f"\n[ALERT] Intercepted new clipboard data.")
                
                # --- THE MERGE: Handing the data to the AI ---
                # We call the function from your ai_bridge file and pass it the copied text
                verdict = ai_bridge.analyze_intent(current_clipboard)
                
                # Print the final result to the screen!
                print(f">>> Llama-3 Analysis: {verdict}")
                print("-" * 50)
                
                last_clipboard_text = current_clipboard
            
            time.sleep(2)
            
        except Exception as e:
            print(f"\n[ERROR] Watchdog encountered an issue: {e}")
            time.sleep(5)

def scan_sys():
    print("[*] Net Immune Watchdog activate. Monitering system activity....")

    # 1. this code executes the last text to prevent the duplicate values.
    last_clipb_text = " "

    # 2. loop starts.
    while True:             # 3. ----------> part A Clipboard moniter <---------- 
        try:                # 4. Pick the text from the clipboard copy.
            current_clipb = pyperclip.paste()

            # 5. If clipboard contents changes, we capture it.
            if current_clipb != last_clipb_text and current_clipb.strip != "":
                print(f"[ALERT] New text dedected in clipboard: {current_clipb}")
                last_clipb_text = current_clipb

                # 6. ----------> End of the clipboard moniter now <----------   

                # 7. ----------> part B Process Monitering <---------- 

            print(".", end = " ", flush = True)         # 8. A little dot(.) to show the process run.

            # 9. (Trainning check) lets see the common notepad runnung is dedect or not
            for process in psutil.process_iter(['name']):
                if process.info['name'] == "Notepad.exe" or process.info['name'] == "notepad.exe":
                    print("\n [info] user just open the Notepad!")

            # 10. ----------> Part C Safety Valve <----------
            # 11. This make s the code to sleep 2 seconds after the execute. 
            # 12. without this like the cpu can run more and more.
            time.sleep(2)
        except Exception as e:
            print(f"\n [ERROR] Watchdog encountered an issue : {e}")
            time.sleep(5)
        
# 13. This triggers the fn if we run the file directly
if __name__ == '__main__':
    scan_sys()
