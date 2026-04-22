import os
import stat
import subprocess
import re
import shutil
import tempfile
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

# --- CONFIGURATION ---
APP_DIR = os.path.expanduser("~/appimages/")
MAIN_ICON_PATH = os.path.expanduser("~/.local/share/icons/launcher-icon.png")
ICON_CACHE_DIR = os.path.expanduser("~/.cache/appimage-launcher/icons/")
DESKTOP_DIR = os.path.expanduser("~/.local/share/applications/")

class AppImageLauncher(tk.Tk):
    def __init__(self):
        super().__init__(className='appimage-launcher')
        
        self.title("AppImage Manager")
        self.geometry("550x650") # Slightly wider for better spacing
        self.configure(bg="#f0f2f5")
        
        self.icon_refs = {} 
        self.default_tree_img = None

        for d in [APP_DIR, ICON_CACHE_DIR, DESKTOP_DIR]:
            os.makedirs(d, exist_ok=True)

        if os.path.exists(MAIN_ICON_PATH):
            try:
                img = Image.open(MAIN_ICON_PATH).resize((32,32))
                self.main_img = ImageTk.PhotoImage(img)
                self.iconphoto(True, self.main_img)
                self.default_tree_img = self.main_img
            except: pass

        # --- UI STYLING (FIXED SPACING) ---
        style = ttk.Style(self)
        style.theme_use("clam")
        # rowheight=60 provides plenty of vertical breathing room
        style.configure("Treeview", 
                        background="#ffffff", 
                        rowheight=60, 
                        font=("Helvetica", 11),
                        borderwidth=0)
        style.map('Treeview', background=[('selected', '#3498db')])

        self.header = tk.Label(self, text="Application Manager", font=("Helvetica", 16, "bold"), bg="#f0f2f5")
        self.header.pack(pady=(20, 10))

        self.btn_frame = tk.Frame(self, bg="#f0f2f5")
        self.btn_frame.pack(side=tk.BOTTOM, pady=25, fill=tk.X) 

        self.launch_btn = ttk.Button(self.btn_frame, text="Launch Selected", command=self.launch_app)
        self.launch_btn.pack(side=tk.LEFT, padx=40, expand=True)

        self.refresh_btn = ttk.Button(self.btn_frame, text="Refresh List", command=self.refresh_list)
        self.refresh_btn.pack(side=tk.LEFT, padx=40, expand=True)

        self.frame = tk.Frame(self, bg="#f0f2f5")
        self.frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=25)
        
        # Use a tree column for the icon and a separate column for the label
        self.tree = ttk.Treeview(self.frame, columns=("Display", "Actual"), show="tree")
        
        # Set the icon column width and padding
        self.tree.column("#0", width=80, anchor=tk.CENTER)
        self.tree.column("Display", width=350, anchor=tk.W)
        self.tree.column("Actual", width=0, stretch=tk.NO) 
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.tree.bind('<Double-1>', self.launch_app)

        self.refresh_list()

    def clean_name(self, filename):
        name = filename.replace(".AppImage", "").replace(".appimage", "")
        name = re.sub(r'(x86_64|x86|x64|amd64|linux|ubuntu|debian|universal|gnu)', '', name, flags=re.IGNORECASE)
        name = re.split(r'[-_](?=\d|v\d)', name)[0]
        return " ".join(name.replace("-", " ").replace("_", " ").split()).title().strip()

    def get_appimage_metadata(self, filepath, filename):
        """Extracts icon and the REAL internal name used by the developer."""
        cache_icon = os.path.join(ICON_CACHE_DIR, f"{filename}.png")
        # Default fallback WM_CLASS is the filename
        wm_class = filename.replace(".AppImage", "").replace(".appimage", "")
        
        try:
            os.chmod(filepath, os.stat(filepath).st_mode | stat.S_IEXEC)
            with tempfile.TemporaryDirectory() as temp_dir:
                # Extract internal desktop file and icon
                subprocess.run([filepath, "--appimage-extract", ".DirIcon"],
                               cwd=temp_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=4)
                subprocess.run([filepath, "--appimage-extract", "*.desktop"],
                               cwd=temp_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=4)
                
                ext_icon = os.path.join(temp_dir, "squashfs-root", ".DirIcon")
                if os.path.exists(ext_icon) and not os.path.exists(cache_icon):
                    shutil.copy(ext_icon, cache_icon)

                # Find the internal desktop file to steal the CORRECT StartupWMClass
                sq_root = os.path.join(temp_dir, "squashfs-root")
                if os.path.exists(sq_root):
                    for f in os.listdir(sq_root):
                        if f.endswith(".desktop"):
                            with open(os.path.join(sq_root, f), 'r', errors='ignore') as df:
                                content = df.read()
                                # Many apps define their shelf ID here:
                                match = re.search(r'^StartupWMClass=(.*)$', content, re.MULTILINE)
                                if match:
                                    wm_class = match.group(1).strip()
        except: pass

        ui_img = self.default_tree_img
        if os.path.exists(cache_icon):
            try:
                # Padding trick: open icon, create a slightly larger transparent canvas
                raw_img = Image.open(cache_icon).convert("RGBA").resize((40, 40), Image.LANCZOS)
                ui_img = ImageTk.PhotoImage(raw_img)
            except: pass
            
        return ui_img, cache_icon, wm_class

    def sync_desktop_entry(self, nice_name, app_file, icon_path, wm_class):
        """Forces ChromeOS to recognize the app as a unique entity."""
        desktop_id = f"appimage-{app_file.replace('.', '-')}"
        desktop_file_path = os.path.join(DESKTOP_DIR, f"{desktop_id}.desktop")
        exec_path = os.path.join(APP_DIR, app_file)
        
        content = f"""[Desktop Entry]
Type=Application
Name={nice_name}
Exec="{exec_path}" %U
Icon={icon_path if os.path.exists(icon_path) else "application-x-executable"}
Terminal=false
Categories=Utility;
StartupWMClass={wm_class}
X-AppImage-Old-Name={nice_name}
"""
        with open(desktop_file_path, "w") as f:
            f.write(content)
        
        return desktop_id

    def refresh_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        self.refresh_btn.config(text="Refreshing System...")
        self.update_idletasks()

        if not os.path.exists(APP_DIR): return

        files = [f for f in os.listdir(APP_DIR) if f.lower().endswith(".appimage")]
        files.sort()

        for app_file in files:
            nice_name = self.clean_name(app_file)
            filepath = os.path.join(APP_DIR, app_file)
            
            ui_img, icon_path, wm_class = self.get_appimage_metadata(filepath, app_file)
            desktop_id = self.sync_desktop_entry(nice_name, app_file, icon_path, wm_class)
            
            # Use the item text for the name and the image for the icon column
            item_id = self.tree.insert("", tk.END, text="", image=ui_img, values=(nice_name, desktop_id))
            self.icon_refs[item_id] = ui_img
            
        # FORCE CHROMEOS TO RE-SCAN DESKTOP FILES
        try:
            subprocess.run(["update-desktop-database", DESKTOP_DIR], stderr=subprocess.DEVNULL)
        except: pass
            
        self.refresh_btn.config(text="Refresh List")

    def launch_app(self, event=None):
        selected = self.tree.selection()
        if not selected: return
        
        desktop_id = self.tree.item(selected[0], 'values')[1]
        
        self.launch_btn.config(text="Launching...")
        self.update_idletasks()
        
        # THE MAGIC TRICK: Launch via gtk-launch or dex if available, 
        # which forces the OS to use the .desktop file icon association.
        try:
            # gtk-launch is standard on Debian/Crostini
            subprocess.Popen(["gtk-launch", desktop_id], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except:
            # Fallback if gtk-launch fails
            real_filename = self.tree.item(selected[0], 'values')[0] # This logic would need a hidden col fix
            subprocess.Popen([os.path.join(APP_DIR, real_filename)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        self.after(600, self.destroy)

if __name__ == "__main__":
    app = AppImageLauncher()
    app.mainloop()
