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
    QApplication, QMainWindow, QPushButton, QVBoxLayout, QWidget, QLabel, QSystemTrayIcon, QMenu, QAction
)
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt
from threading import Thread
import os

# Path to the CSV file
CSV_FILE = "process_tracking.csv"

# List of processes to monitor
PROCESSES_TO_TRACK = ["chrome.exe", "steam.exe", "Discord.exe", "msedge.exe", "explorer.exe", "Spotify.exe", "OneDrive.exe"]

# Path to the icon
ICON_PATH = r"C:\Users\User\OneDrive\College\Villanova University\(11) Super Duper Senior Year (Semester 2)\Information Systems Capstone\Capstone Project\Images\ZacsBitmojiFace.png"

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

class GraphWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Application Time Graph")
        self.setGeometry(150, 150, 800, 600)

        layout = QVBoxLayout()

        self.canvas = FigureCanvas(Figure(figsize=(8, 6)))
        layout.addWidget(self.canvas)

        self.axes = self.canvas.figure.add_subplot(111)
        back_button = QPushButton("Back")
        back_button.clicked.connect(self.close)
        layout.addWidget(back_button)

        self.setLayout(layout)
        self.plot_graph()

    def plot_graph(self):
        """Generate a bar graph of total application usage time."""
        try:
            print("Plotting graph...")
            csv_durations = read_csv_and_summarize()
            current_durations = get_current_running_durations()

            # Combine CSV data and current running process data
            total_durations = defaultdict(float, csv_durations)
            for process, duration in current_durations.items():
                total_durations[process] += duration

            if not total_durations:
                self.axes.text(0.5, 0.5, "No data available", ha="center", va="center", fontsize=12)
                self.axes.set_title("Applications Open Time")
                self.canvas.draw()
                return

            # Sort and prepare data for plotting
            sorted_durations = sorted(total_durations.items(), key=lambda x: x[1], reverse=True)
            processes = [item[0] for item in sorted_durations]
            durations = [item[1] for item in sorted_durations]

            self.axes.clear()
            self.axes.bar(processes, durations)
            self.axes.set_xlabel("Applications")
            self.axes.set_ylabel("Total Time Active (Hours)")
            self.axes.set_title("Applications Open Time (Including Currently Running)")
            self.axes.tick_params(axis="x", rotation=45)
            self.canvas.draw()
            print("Graph plotted successfully.")
        except Exception as e:
            print(f"Error while plotting graph: {e}")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Application Tracker")
        self.setGeometry(100, 100, 500, 300)

        # Main layout
        main_layout = QVBoxLayout()

        # Title label (Top 10%)
        title_label = QLabel("Welcome To Thomas Garcia's Software Tracker")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 18px; font-weight: bold;")  # Adjust font size and style
        main_layout.addWidget(title_label, stretch=1)  # Add the title with a stretch factor

        # Button layout (Bottom 90%)
        button_layout = QVBoxLayout()

        # Add "Application Time Graph" button
        self.graph_button = QPushButton("Application Time Graph")
        self.graph_button.clicked.connect(self.show_graph_window)
        button_layout.addWidget(self.graph_button)

        # Add "Minimize to Tray" button
        self.minimize_button = QPushButton("Minimize to Tray")
        self.minimize_button.clicked.connect(self.minimize_to_tray)
        button_layout.addWidget(self.minimize_button)

        # Spacer for the bottom buttons
        button_container = QWidget()
        button_container.setLayout(button_layout)
        main_layout.addWidget(button_container, stretch=9)  # Buttons occupy the bottom 90%

        # Set central widget
        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

        # Initialize system tray icon
        if not QSystemTrayIcon.isSystemTrayAvailable():
            print("System tray is not available.")
            return

        self.tray_icon = QSystemTrayIcon(self)
        if os.path.exists(ICON_PATH):
            self.tray_icon.setIcon(QIcon(ICON_PATH))
        else:
            print("Icon file not found. Using default icon.")
            self.tray_icon.setIcon(QIcon.fromTheme("application-exit"))  # Fallback icon

        self.tray_icon.setVisible(True)

        tray_menu = QMenu(self)
        show_action = QAction("Show", self)
        show_action.triggered.connect(self.show)
        tray_menu.addAction(show_action)

        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(QApplication.quit)
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)

    def show_graph_window(self):
        """Open the GraphWindow."""
        try:
            print("Opening GraphWindow...")
            self.graph_window = GraphWindow(self)
            self.graph_window.show()
        except Exception as e:
            print(f"Error opening GraphWindow: {e}")

    def minimize_to_tray(self):
        """Minimize the main window to the tray."""
        self.hide()
        self.tray_icon.showMessage("Minimized to Tray", "The application is running in the background.", QSystemTrayIcon.Information, 3000)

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
