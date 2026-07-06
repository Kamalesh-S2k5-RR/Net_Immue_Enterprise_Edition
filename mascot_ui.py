import tkinter as tk
from PIL import Image, ImageTk
import json
import os
import keyboard

CONFIG_FILE = "config.json"

class MascotWidget:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        
        self.transparent_color = 'black'
        self.root.config(bg=self.transparent_color)
        self.root.wm_attributes("-transparentcolor", self.transparent_color)
        
        # 1. LOAD SAVED SKIN OR DEFAULT TO MINIMAL
        self.current_skin = self.load_saved_skin()
        
        self.label = tk.Label(self.root, bg=self.transparent_color)
        self.label.pack()
        
        self.update_skin_display()
        
        # 2. BIND MOUSE ACTIONS
        self.label.bind("<ButtonPress-1>", self.start_drag)
        self.label.bind("<B1-Motion>", self.do_drag)
        self.label.bind("<Button-3>", self.show_context_menu)

        # double left click to sleep
        self.label.bind("<Double-Button-1>", self.temporary_sleep)

        #the backgroundglobal key 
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
        self.skin_menu.add_command(label="Cyber Bot", command=lambda: self.change_skin("cyber"))
        self.skin_menu.add_command(label="God of War Bot", command=lambda: self.change_skin("gow"))
        self.skin_menu.add_command(label="Minimal Bot", command=lambda: self.change_skin("minimal"))
        self.skin_menu.add_command(label="Pirate Bot", command=lambda: self.change_skin("pirate"))
        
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
        """Squeezes and renders the current skin's image file onto the screen."""
        # UPDATED: Now points to the 'assets' folder and appends '_norm.png'
        image_path = f"assets/{self.current_skin}_norm.png"
        
        # Fallback safeguard
        if not os.path.exists(image_path):
            print(f"Warning: {image_path} not found! Falling back to minimal.")
            image_path = "assets/minimal_norm.png"
            
        raw_image = Image.open(image_path)
        resized_image = raw_image.resize((100, 100), Image.Resampling.LANCZOS)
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
        # 300,000 milliseconds = 5 minutes. 
        # (Change to 5000 if you want to test it in 5 seconds!)
        self.root.after(300000, self.wake_bot)

    def hotkey_wake(self):
        # This safely talks to the main UI thread from the background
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

if __name__ == "__main__":
    app = MascotWidget()
    app.run()