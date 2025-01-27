import sys

import psutil
import time
import csv
import matplotlib.pyplot as plt
from collections import defaultdict
from datetime import datetime
from PyQt5.QtWidgets import QApplication, QMainWindow, QPushButton, QVBoxLayout, QWidget, QSystemTrayIcon, QMenu, QAction
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt
from threading import Thread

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
    while True:
        try:
            current_processes = {proc.info["name"]: proc for proc in psutil.process_iter(["name"])}
            # Check for newly opened processes
            for process_name in PROCESSES_TO_TRACK:
                if any(proc.lower() == process_name.lower() for proc in current_processes) and process_name not in active_processes:
                    active_processes[process_name] = datetime.now()
                    print(f"{process_name} opened at {active_processes[process_name]}")

            # Check for closed processes
            for process_name in list(active_processes.keys()):
                if process_name not in current_processes:
                    time_opened = active_processes.pop(process_name)
                    time_closed = datetime.now()
                    duration = (time_closed - time_opened).total_seconds() / 3600  # Duration in hours
                    log_to_csv(process_name, time_opened, time_closed, duration)
                    print(f"{process_name} closed at {time_closed}")

            time.sleep(1)  # Check every second
        except KeyboardInterrupt:
            print("Tracking stopped.")
            break


# Log process details to CSV file
def log_to_csv(process_name, time_opened, time_closed, duration):
    with open(CSV_FILE, mode="a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([process_name, time_opened.date(), time_closed.date(), time_opened.time(), time_closed.time(), round(duration, 2)])


# Read CSV and summarize total time for each application
def read_csv_and_summarize():
    process_durations = defaultdict(float)
    try:
        with open(CSV_FILE, mode="r") as file:
            reader = csv.DictReader(file)
            for row in reader:
                process_name = row["Process Name"]
                total_time = float(row["Total Time Active (Hours)"])
                process_durations[process_name] += total_time
    except FileNotFoundError:
        print("CSV file not found. Starting fresh.")
    return process_durations


# Calculate durations for currently running processes
def get_current_running_durations():
    current_durations = {}
    now = datetime.now()
    for proc in psutil.process_iter(["name"]):
        try:
            process_name = proc.info["name"]
            if process_name in PROCESSES_TO_TRACK:
                start_time = proc.create_time()
                duration_seconds = (now - datetime.fromtimestamp(start_time)).total_seconds()
                current_durations[process_name] = duration_seconds / 3600  # Convert to hours
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    return current_durations


# Combine CSV and current running durations to create a graph
def create_combined_graph():
    csv_durations = read_csv_and_summarize()
    current_durations = get_current_running_durations()

    # Combine durations
    total_durations = defaultdict(float, csv_durations)
    for process, duration in current_durations.items():
        total_durations[process] += duration

    # Sort processes alphabetically
    sorted_processes = sorted(total_durations.items())
    processes = [item[0] for item in sorted_processes]
    durations = [item[1] for item in sorted_processes]

    # Create the bar graph
    plt.figure(figsize=(10, 6))
    plt.bar(processes, durations)
    plt.xlabel("Application")
    plt.ylabel("Total Time Active (Hours)")
    plt.title("Applications Open Time (Including Currently Running)")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.show()


# GUI Application
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Application Tracker")
        self.setGeometry(100, 100, 500, 200)

        # Layout for buttons
        layout = QVBoxLayout()
        self.graph_button = QPushButton("Application Time Graph")
        self.graph_button.clicked.connect(create_combined_graph)
        layout.addWidget(self.graph_button)

        # Add placeholders for additional buttons
        for i in range(9):
            button = QPushButton(f"Button {i + 2}")
            button.setEnabled(False)  # Example: Disable unused buttons for now
            layout.addWidget(button)

        # Set central widget
        central_widget = QWidget()
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

        # System Tray
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(QIcon("icon.png"))  # Replace with your own icon file
        self.tray_icon.setVisible(True)

        # Tray menu
        tray_menu = QMenu(self)
        show_action = QAction("Show", self)
        show_action.triggered.connect(self.show)
        tray_menu.addAction(show_action)

        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.quit_application)
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)

        # Hide to tray when minimized
        self.tray_icon.activated.connect(self.tray_activated)

    def tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.show()

    def quit_application(self):
        self.tray_icon.hide()
        QApplication.quit()


# Run the tracking and GUI in separate threads
def main():
    initialize_csv()
    tracking_thread = Thread(target=track_processes, daemon=True)
    tracking_thread.start()

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
