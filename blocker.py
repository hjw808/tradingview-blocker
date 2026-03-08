"""
TradingView Blocker Application
Blocks TradingView from running between 8:00 AM and 5:30 PM Brisbane time.
Runs in the system tray.
"""

import threading
import time
import tkinter as tk
from tkinter import messagebox
from datetime import datetime
from zoneinfo import ZoneInfo
import psutil
import pystray
from PIL import Image, ImageDraw
import random

# Configuration
BLOCKED_START_HOUR = 8      # 8:00 AM
BLOCKED_START_MINUTE = 0
BLOCKED_END_HOUR = 17       # 5:30 PM
BLOCKED_END_MINUTE = 30
BRISBANE_TZ = ZoneInfo("Australia/Brisbane")
CHECK_INTERVAL = 2  # seconds between process checks

# Process names to block (TradingView desktop app)
BLOCKED_PROCESSES = [
    "tradingview.exe",
    "TradingView.exe",
]

# Messages to display when caught
SHAME_MESSAGES = [
    "Trading outside your hours? Really? You know better than this.",
    "Your trading hours haven't started. Close it and get back to work.",
    "No trading without your full setup. You set this rule for a reason.",
    "Caught you. Wait until 5:30 PM like the disciplined trader you're trying to be.",
    "TradingView is BLOCKED until 5:30 PM. You already knew that.",
    "Nice try. Come back after 5:30 PM Brisbane time.",
    "You set these rules yourself. Respect them.",
    "BLOCKED. Follow your own rules — that's the whole point.",
]


class TradingViewBlocker:
    def __init__(self):
        self.running = True
        self.icon = None
        self.blocked_count = 0

    def is_blocked_time(self) -> bool:
        """Check if current Brisbane time is within blocked hours."""
        now = datetime.now(BRISBANE_TZ)
        current_minutes = now.hour * 60 + now.minute
        blocked_start = BLOCKED_START_HOUR * 60 + BLOCKED_START_MINUTE
        blocked_end = BLOCKED_END_HOUR * 60 + BLOCKED_END_MINUTE
        return blocked_start <= current_minutes < blocked_end

    def get_status_text(self) -> str:
        """Get current status for menu display."""
        now = datetime.now(BRISBANE_TZ)
        time_str = now.strftime("%I:%M %p")
        if self.is_blocked_time():
            return f"BLOCKING (Brisbane: {time_str})"
        else:
            return f"Allowed (Brisbane: {time_str})"

    def show_shame_popup(self):
        """Show a popup window shaming the user."""
        def show_popup():
            root = tk.Tk()
            root.withdraw()  # Hide the main window
            root.attributes('-topmost', True)  # Make sure it appears on top
            message = random.choice(SHAME_MESSAGES)
            now = datetime.now(BRISBANE_TZ)
            time_str = now.strftime("%I:%M %p")
            full_message = f"{message}\n\nCurrent Brisbane time: {time_str}\nTrading allowed after: 5:30 PM"
            messagebox.showwarning("TRADING BLOCKED!", full_message)
            root.destroy()

        # Run popup in separate thread to not block the monitor
        popup_thread = threading.Thread(target=show_popup, daemon=True)
        popup_thread.start()

    def kill_tradingview(self):
        """Find and kill TradingView processes."""
        for proc in psutil.process_iter(['name', 'pid']):
            try:
                proc_name = proc.info['name']
                if proc_name and proc_name.lower() in [p.lower() for p in BLOCKED_PROCESSES]:
                    proc.kill()
                    self.blocked_count += 1
                    print(f"Blocked TradingView (PID: {proc.info['pid']}) - Total blocks: {self.blocked_count}")
                    self.show_shame_popup()
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass

    def monitor_loop(self):
        """Main monitoring loop that runs in background."""
        while self.running:
            if self.is_blocked_time():
                self.kill_tradingview()
            time.sleep(CHECK_INTERVAL)

    def create_icon_image(self, blocking: bool) -> Image.Image:
        """Create a simple icon - red when blocking, green when allowed."""
        size = 64
        image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)

        if blocking:
            # Red circle with X for blocking
            draw.ellipse([4, 4, size-4, size-4], fill='#e74c3c', outline='#c0392b', width=2)
            # Draw X
            draw.line([18, 18, size-18, size-18], fill='white', width=4)
            draw.line([18, size-18, size-18, 18], fill='white', width=4)
        else:
            # Green circle with checkmark for allowed
            draw.ellipse([4, 4, size-4, size-4], fill='#27ae60', outline='#1e8449', width=2)
            # Draw checkmark
            draw.line([18, 32, 28, 44], fill='white', width=4)
            draw.line([28, 44, 48, 20], fill='white', width=4)

        return image

    def update_icon(self):
        """Update icon based on current blocking status."""
        while self.running:
            if self.icon:
                blocking = self.is_blocked_time()
                self.icon.icon = self.create_icon_image(blocking)
                self.icon.title = f"TradingView Blocker - {self.get_status_text()}"
            time.sleep(30)  # Update icon every 30 seconds

    def on_quit(self, icon, item):
        """Handle quit menu action."""
        self.running = False
        icon.stop()

    def create_menu(self):
        """Create system tray menu."""
        return pystray.Menu(
            pystray.MenuItem(
                lambda text: self.get_status_text(),
                None,
                enabled=False
            ),
            pystray.MenuItem(
                lambda text: f"Blocks today: {self.blocked_count}",
                None,
                enabled=False
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Blocked: 8:00 AM - 5:30 PM",
                None,
                enabled=False
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", self.on_quit)
        )

    def run(self):
        """Start the blocker application."""
        print("TradingView Blocker starting...")
        print(f"Blocking TradingView between {BLOCKED_START_HOUR}:{BLOCKED_START_MINUTE:02d} AM and {BLOCKED_END_HOUR-12}:{BLOCKED_END_MINUTE:02d} PM Brisbane time")

        # Start monitoring thread
        monitor_thread = threading.Thread(target=self.monitor_loop, daemon=True)
        monitor_thread.start()

        # Start icon update thread
        icon_thread = threading.Thread(target=self.update_icon, daemon=True)
        icon_thread.start()

        # Create and run system tray icon
        blocking = self.is_blocked_time()
        self.icon = pystray.Icon(
            "TradingView Blocker",
            self.create_icon_image(blocking),
            f"TradingView Blocker - {self.get_status_text()}",
            menu=self.create_menu()
        )

        print("Running in system tray. Right-click icon for menu.")
        self.icon.run()


if __name__ == "__main__":
    blocker = TradingViewBlocker()
    blocker.run()
