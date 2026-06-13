import tkinter as tk
from tkinter import ttk, messagebox
import psutil
import time
import threading
import os
import sys
import winreg as reg
from win10toast import ToastNotifier

class BatteryShutdownApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🔋 Battery Auto Shutdown")
        self.root.geometry("460x340")
        self.root.resizable(False, False)
        
        self.monitoring = False
        self.threshold = tk.IntVar(value=10)
        self.autostart_var = tk.BooleanVar(value=self.is_in_startup())
        self.toaster = ToastNotifier()
        
        self.create_widgets()
        
    def create_widgets(self):
        title = ttk.Label(self.root, text="🔋 Battery Auto Shutdown", font=("Helvetica", 16, "bold"))
        title.pack(pady=15)
        
        self.status_var = tk.StringVar(value="Status: Stopped")
        self.status_label = ttk.Label(self.root, textvariable=self.status_var, font=("Helvetica", 11))
        self.status_label.pack(pady=5)
        
        self.battery_var = tk.StringVar(value="Battery: Checking...")
        self.battery_label = ttk.Label(self.root, textvariable=self.battery_var)
        self.battery_label.pack(pady=5)
        
        # Threshold
        frame = ttk.LabelFrame(self.root, text="Settings", padding=10)
        frame.pack(pady=10, padx=20, fill="x")
        
        ttk.Label(frame, text="Shutdown when battery ≤").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        spin = ttk.Spinbox(frame, from_=5, to=50, textvariable=self.threshold, width=6)
        spin.grid(row=0, column=1, padx=5)
        ttk.Label(frame, text="%").grid(row=0, column=2, sticky="w")
        
        # Autostart
        ttk.Checkbutton(frame, text="Auto-start with Windows", variable=self.autostart_var,
                        command=self.toggle_autostart).grid(row=1, column=0, columnspan=3, pady=8)
        
        # Buttons
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(pady=20)
        
        self.start_btn = ttk.Button(btn_frame, text="▶ Start Monitoring", command=self.start_monitoring)
        self.start_btn.pack(side=tk.LEFT, padx=10)
        
        self.stop_btn = ttk.Button(btn_frame, text="⏹ Stop", command=self.stop_monitoring, state="disabled")
        self.stop_btn.pack(side=tk.LEFT, padx=10)
        
        ttk.Button(self.root, text="Exit", command=self.on_exit).pack(pady=5)
        
        self.update_battery_info()
        
    def update_battery_info(self):
        try:
            battery = psutil.sensors_battery()
            if battery:
                status = "✅ Plugged In" if battery.power_plugged else "🔴 On Battery"
                self.battery_var.set(f"Battery: {battery.percent}% | {status}")
            else:
                self.battery_var.set("Battery: No battery detected")
        except:
            self.battery_var.set("Battery: Error")
        self.root.after(5000, self.update_battery_info)
        
    def send_notification(self, title, msg, duration=10):
        try:
            self.toaster.show_toast(title, msg, duration=duration, threaded=True)
        except:
            pass  # Fallback if notification fails
        
    def monitor_battery(self):
        warning_sent = False
        
        while self.monitoring:
            try:
                battery = psutil.sensors_battery()
                if battery and not battery.power_plugged:
                    percent = battery.percent
                    
                    if percent <= self.threshold.get() + 5 and not warning_sent:
                        self.send_notification(
                            "⚠️ Low Battery Warning",
                            f"Battery at {percent}%. Computer will shutdown in ~5 minutes if it reaches {self.threshold.get()}%",
                            duration=15
                        )
                        warning_sent = True
                    
                    if percent <= self.threshold.get():
                        self.status_var.set(f"Status: Battery critical ({percent}%) → Final warning!")
                        self.send_notification(
                            "🚨 Shutdown Imminent",
                            f"Battery at {percent}%. Shutting down in 60 seconds!",
                            duration=20
                        )
                        time.sleep(60)  # 1 minute final warning
                        os.system("shutdown /s /t 0")
                        return
                    
                    self.status_var.set(f"Status: Monitoring... ({percent}%)")
                else:
                    warning_sent = False
                    self.status_var.set("Status: Monitoring... (Plugged in)")
            except:
                self.status_var.set("Status: Error")
            
            time.sleep(15)
    
    def start_monitoring(self):
        if self.monitoring:
            return
        self.monitoring = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_var.set("Status: Monitoring started...")
        
        thread = threading.Thread(target=self.monitor_battery, daemon=True)
        thread.start()
        
    def stop_monitoring(self):
        self.monitoring = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_var.set("Status: Stopped")
        
    def is_in_startup(self):
        try:
            key = reg.OpenKey(reg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, reg.KEY_READ)
            reg.QueryValueEx(key, "BatteryAutoShutdown")
            reg.CloseKey(key)
            return True
        except:
            return False
        
    def toggle_autostart(self):
        try:
            key = reg.OpenKey(reg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, reg.KEY_SET_VALUE)
            if self.autostart_var.get():
                # Use pythonw.exe for silent start (no console)
                exe_path = sys.executable
                if "python.exe" in exe_path:
                    exe_path = exe_path.replace("python.exe", "pythonw.exe")
                script_path = os.path.abspath(sys.argv[0])
                reg.SetValueEx(key, "BatteryAutoShutdown", 0, reg.REG_SZ, f'"{exe_path}" "{script_path}"')
            else:
                try:
                    reg.DeleteValue(key, "BatteryAutoShutdown")
                except:
                    pass
            reg.CloseKey(key)
            messagebox.showinfo("Auto-start", "Setting updated successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update startup: {e}")
            self.autostart_var.set(not self.autostart_var.get())
        
    def on_exit(self):
        if self.monitoring:
            if messagebox.askyesno("Exit", "Monitoring is running.\nStop monitoring and exit?"):
                self.stop_monitoring()
                self.root.quit()
        else:
            self.root.quit()
        
    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self.on_exit)
        self.root.mainloop()


if __name__ == "__main__":
    if not psutil.sensors_battery():
        messagebox.showwarning("Warning", "No battery detected!\nThis tool works best on laptops.")
    
    app = BatteryShutdownApp()
    app.run()