import psutil
import time
import csv
import matplotlib
matplotlib.use("Qt5Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from collections import defaultdict
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QVBoxLayout, QWidget, QSystemTrayIcon, QMenu, QAction
)
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt
from threading import Thread
import os

# Path to the CSV file
CSV_FILE = "process_tracking.csv"

# List of processes to monitor
PROCESSES_TO_TRACK = ["chrome.exe", "steam.exe", "Discord.exe", "msedge.exe", "explorer.exe", "Spotify.exe", "OneDrive.exe"]

# Dictionary to track process start times
active_processes = {}


# Initialize CSV file with headers if it doesn't exist
def initialize_csv():
    try:
        with open(CSV_FILE, mode="x", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["Process Name", "Date Opened", "Date Closed", "Time Opened", "Time Closed",
                             "Total Time Active (Hours)"])
    except FileExistsError:
        pass


# Check if processes are running and log events
def track_processes():
    global active_processes
    print("Starting process tracking...")
    while True:
        try:
            current_processes = {proc.info["name"]: proc for proc in psutil.process_iter(["name"])}
            for process_name in PROCESSES_TO_TRACK:
                if process_name.lower() in (proc.lower() for proc in current_processes) and process_name not in active_processes:
                    active_processes[process_name] = datetime.now()
                    print(f"{process_name} opened at {active_processes[process_name]}")

            for process_name in list(active_processes.keys()):
                if process_name not in current_processes:
                    time_opened = active_processes.pop(process_name)
                    time_closed = datetime.now()
                    duration = (time_closed - time_opened).total_seconds() / 3600
                    log_to_csv(process_name, time_opened, time_closed, duration)
                    print(f"{process_name} closed at {time_closed}")

            time.sleep(1)
        except Exception as e:
            print(f"Error in tracking processes: {e}")


def log_to_csv(process_name, time_opened, time_closed, duration):
    with open(CSV_FILE, mode="a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([process_name, time_opened.date(), time_closed.date(), time_opened.time(), time_closed.time(), round(duration, 2)])

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Application Tracker")
        self.setGeometry(100, 100, 500, 200)

        # Layout for buttons
        layout = QVBoxLayout()

        # Add "Application Time Graph" button
        self.graph_button = QPushButton("Application Time Graph")
        self.graph_button.clicked.connect(self.show_graph_window)  # Connect to GraphWindow
        layout.addWidget(self.graph_button)

        # Add "Minimize to Tray" button
        self.minimize_button = QPushButton("Minimize to Tray")
        self.minimize_button.clicked.connect(self.minimize_to_tray)
        layout.addWidget(self.minimize_button)

        # Add placeholder buttons
        for i in range(8):  # Add 8 placeholder buttons
            button = QPushButton(f"Button {i + 2}")
            button.setEnabled(False)  # Disable placeholder buttons for now
            layout.addWidget(button)

        # Set the layout to the central widget
        central_widget = QWidget()
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

        # Initialize system tray icon
        if not QSystemTrayIcon.isSystemTrayAvailable():
            print("System tray is not available.")
            return

        print("Initializing tray icon...")
        self.tray_icon = QSystemTrayIcon(self)
        icon_path = r"C:\Users\User\OneDrive\College\Villanova University\(11) Super Duper Senior Year (Semester 2)\Information Systems Capstone\Capstone Project\Images\ZacsBitmojiFace.png"
        if os.path.exists(icon_path):
            self.tray_icon.setIcon(QIcon(icon_path))
        else:
            print("Icon file not found. Using default icon.")
            self.tray_icon.setIcon(QIcon.fromTheme("application-exit"))  # Fallback icon

        self.tray_icon.setVisible(True)
        print("Tray icon visibility set to True.")

        # Add menu to tray icon
        tray_menu = QMenu(self)

        # "Show" action
        show_action = QAction("Show", self)
        show_action.triggered.connect(self.restore_from_tray)
        tray_menu.addAction(show_action)

        # "Quit" action
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.quit_application)
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)

        # Restore on single click
        self.tray_icon.activated.connect(self.tray_icon_activated)

    def show_graph_window(self):
        """Open the GraphWindow."""
        print("Opening GraphWindow...")
        self.graph_window = GraphWindow(self)  # Create and show the graph window
        self.graph_window.show()

    def minimize_to_tray(self):
        """Minimize the main window to the tray."""
        print("Minimizing to tray...")
        self.hide()
        self.tray_icon.showMessage(
            "Minimized to Tray",
            "The application is running in the background.",
            QSystemTrayIcon.Information,
            3000
        )

    def restore_from_tray(self):
        """Restore the main window from the tray."""
        print("Restoring window from tray...")
        self.show()
        self.setWindowState(Qt.WindowNoState)
        self.activateWindow()

    def tray_icon_activated(self, reason):
        """Handle tray icon single click."""
        if reason == QSystemTrayIcon.Trigger:
            print("Tray icon clicked. Restoring window...")
            self.restore_from_tray()

    def quit_application(self):
        """Quit the application."""
        print("Quitting application...")
        self.tray_icon.hide()
        QApplication.quit()


def main():
    initialize_csv()
    tracking_thread = Thread(target=track_processes, daemon=True)
    tracking_thread.start()

    app = QApplication([])
    window = MainWindow()
    window.show()
    app.exec_()


if __name__ == "__main__":
    main()
