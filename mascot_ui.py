import tkinter as tk
from PIL import Image, ImageTk
import json
import os
# import pywinstyles
import keyboard
from tkinterdnd2 import TkinterDnD, DND_FILES # Correctly importing the DND classes
from agents import UIDropzoneScanner

CONFIG_FILE = "skins.json"

class MascotWidget:
    def __init__(self):
        # ─── MODIFIED FOUNDATION ──────────────────────────────────────────
        self.root = TkinterDnD.Tk()
        # Boot up the backend dropzone engine
        self.dropzone_backend = UIDropzoneScanner()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)

        # THE V1 SECRET: Use #000001 instead of 'black' to prevent hole-punching
        self.transparent_color = "#000001"
        self.root.config(bg=self.transparent_color)
        self.root.wm_attributes("-transparentcolor", self.transparent_color)
        
        # 1. LOAD SAVED SKIN OR DEFAULT TO MINIMAL
        self.current_skin = self.load_saved_skin()
        
        self.label = tk.Label(self.root, bg=self.transparent_color)
        self.label.pack()
        
        self.update_skin_display()
        # ─── ADDED DRAG AND DROP TARGET REGISTRATION ──────────────────────
        # This registers the label as a file drop zone and binds the drop event
        self.label.drop_target_register(DND_FILES)
        self.label.dnd_bind('<<Drop>>', self.handle_file_drop)
        
        # 2. BIND MOUSE ACTIONS
        self.label.bind("<ButtonPress-1>", self.start_drag)
        self.label.bind("<B1-Motion>", self.do_drag)
        self.label.bind("<Button-3>", self.show_context_menu)

        # double left click to sleep
        self.label.bind("<Double-Button-1>", self.temporary_sleep)

        # the background global key 
        keyboard.add_hotkey('shift+`', self.hotkey_wake)
        
        # 3. BUILD THE RIGHT-CLICK CONTEXT MENU
        self.menu = tk.Menu(self.root, tearoff=0)
        self.skin_menu = tk.Menu(self.menu, tearoff=0)

        # Modern Dark Mode Styling Parameters
        menu_style = {
            "bg": "#2b2b2b",              # Dark grey background
            "fg": "#ffffff",              # White text
            "activebackground": "#007acc",# Hacker-blue highlight when hovering
            "activeforeground": "#ffffff",# White text when hovering
            "font": ("Segoe UI", 10, "bold"), # Modern Windows font
            "relief": "flat",             # Removes the ugly 3D border
            "bd": 1                       # Thin border
        }

        # Apply the style to the main menu and the sub-menu
        self.menu = tk.Menu(self.root, tearoff=0, **menu_style)
        self.skin_menu = tk.Menu(self.menu, tearoff=0, **menu_style)
        
        # Updated to match your exact asset prefixes
        self.skin_menu.add_command(label="Neon", command=lambda: self.change_skin("neon"))
        self.skin_menu.add_command(label="Kratos", command=lambda: self.change_skin("gow"))
        self.skin_menu.add_command(label="Minimal", command=lambda: self.change_skin("minimal"))
        self.skin_menu.add_command(label="Pirate", command=lambda: self.change_skin("pirate"))
        
        self.menu.add_cascade(label="Change Skin", menu=self.skin_menu)
        self.menu.add_separator()
        self.menu.add_command(label="Sleep Bot", command=self.indefinite_sleep)
        self.menu.add_command(label="Exit Program", command=self.root.destroy)
        
        # 1. Ask Windows how wide the current monitor is
        screen_width = self.root.winfo_screenwidth()
        
        # 2. Calculate the exact center (Screen Width / 2) minus half the bot's size
        x_center = int((screen_width / 2) - 40)
        
        # 3. Set it to spawn at x_center, and 20 pixels down from the very top of the screen
        self.root.geometry(f"+{x_center}+20")

    # --- ADDED DROP HANDLER LOGIC ---
    def handle_file_drop(self, event):
        # 1. Safely split multiple dropped files into a proper list
        dropped_files = self.root.tk.splitlist(event.data)
        
        print(f"\n[*] UI Dropzone Intercepted {len(dropped_files)} file(s). Initiating bulk scan...")
        self.set_temporary_status_skin("idle")
        
        # 2. Pass the entire list to the processor
        self.root.after(1000, lambda: self.process_multiple_scans(dropped_files))

    def process_multiple_scans(self, file_list):
        overall_threat = False
        
        # 3. Loop through and scan every single file in the batch
        for file_path in file_list:
            verdict, explanation = self.dropzone_backend.scan_dropped_file(file_path)
            
            if verdict == "THREAT":
                print(f"\n>>> UI Verdict: [DANGER] {explanation}")
                overall_threat = True # If even one file is bad, mark the whole batch as a threat
            elif verdict == "SAFE":
                print(f"\n>>> UI Verdict: [SAFE] {explanation}")
            else:
                print(f"\n>>> UI Verdict: [ERROR] {explanation}")
                
        # 4. Change the bot's face based on the WORST result from the batch
        if overall_threat:
            self.set_temporary_status_skin("alert")
        else:
            self.set_temporary_status_skin("safe")
            
        # Return to the normal idle animation after 3 seconds
        self.root.after(3000, self.update_skin_display)

    def process_scan_result(self, file_path):
        if "malicious" in file_path.lower() or file_path.endswith(".exe"):
            print(f">>> UI Dropzone Verdict: [DANGER] Threat detected in {file_path}")
            # FIX: Removed the underscore
            self.set_temporary_status_skin("alert")
        else:
            print(f">>> UI Dropzone Verdict: [SAFE] File clear.")
            # FIX: Removed the underscore
            self.set_temporary_status_skin("safe")
            
        self.root.after(3000, self.update_skin_display)

    def set_temporary_status_skin(self, status_suffix):
        image_path = f"assets/{self.current_skin}_{status_suffix}.png"
        
        if not os.path.exists(image_path):
            image_path = f"assets/minimal_{status_suffix}.png"

        if os.path.exists(image_path):
            raw_image = Image.open(image_path)
            resized_image = raw_image.resize((100, 100))
            
            # FIX: We put this line back!
            self.bot_image = ImageTk.PhotoImage(resized_image)
            
            self.label.config(image=self.bot_image)

    # --- SKIN & STORAGE LOGIC ---
    def load_saved_skin(self):
        """Reads config.json to check what skin the user last picked."""
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    config = json.load(f)
                    return config.get("skin", "minimal") # Defaults to minimal
            except Exception:
                return "minimal"
        return "minimal"

    def save_skin_choice(self, skin_name):
        """Writes the chosen skin to config.json."""
        config = {"skin": skin_name}
        with open(CONFIG_FILE, "w") as f:
            json.dump(config, f)

    def update_skin_display(self):
        image_path = f"assets/{self.current_skin}_idle.png" 
        
        if not os.path.exists(image_path):
            print(f"Warning: {image_path} not found! Falling back to minimal.")
            image_path = "assets/minimal_idle.png" 
            
        raw_image = Image.open(image_path)
        resized_image = raw_image.resize((100, 100))
        
        # FIX: We put this line back here too!
        self.bot_image = ImageTk.PhotoImage(resized_image)
        
        self.label.config(image=self.bot_image)

    def change_skin(self, skin_name):
        """Triggered when user picks a skin from the menu."""
        self.current_skin = skin_name
        self.update_skin_display()
        self.save_skin_choice(skin_name)

    # --- INTERACTION CONTROLS ---
    def show_context_menu(self, event):
        self.menu.post(event.x_root, event.y_root)

    def indefinite_sleep(self):
        self.root.withdraw() 
        print("[System] Avatar sleeping indefinitely. Press Shift+` to wake.")

    def temporary_sleep(self, event):
        self.root.withdraw()
        print("[System] Avatar sleeping for 5 minutes...")
        self.root.after(300000, self.wake_bot)

    def hotkey_wake(self):
        self.root.after(0, self.wake_bot)

    def wake_bot(self):
        self.root.deiconify() 
        print("[System] Avatar is awake!")
        
    def start_drag(self, event):
        self.x = event.x
        self.y = event.y

    def do_drag(self, event):
        x = self.root.winfo_pointerx() - self.x
        y = self.root.winfo_pointery() - self.y
        self.root.geometry(f"+{x}+{y}")

    def run(self):
        self.root.mainloop()

    def process_scan_result(self, file_path):
        # 1. Receive BOTH the verdict and the explanation from agents.py
        verdict, explanation = self.dropzone_backend.scan_dropped_file(file_path)
        
        # 2. Print the exact AI explanation directly in the UI output
        if verdict == "THREAT":
            print(f"\n>>> UI Verdict: [DANGER] {explanation}")
            self.set_temporary_status_skin("alert")
            
        elif verdict == "SAFE":
            print(f"\n>>> UI Verdict: [SAFE] {explanation}")
            self.set_temporary_status_skin("safe")
            
        else:
            print(f"\n>>> UI Verdict: [ERROR] {explanation}")
            self.set_temporary_status_skin("idle") 
            
        # Return to the normal idle animation after 3 seconds
        self.root.after(3000, self.update_skin_display)

if __name__ == "__main__":
    app = MascotWidget()
    app.run()