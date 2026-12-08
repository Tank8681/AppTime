
import logging

logging.basicConfig(level=logging.WARNING)  # Suppress debug and info logs
logger = logging.getLogger(__name__)

import csv
import matplotlib
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QStackedWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QGridLayout, QScrollArea, QFrame, QMessageBox, QComboBox
)
from PyQt5.QtCore import QPoint, Qt
from datetime import timedelta, date, datetime
import sys
from threading import Lock, Thread
import os
from collections import defaultdict
import psutil
#import calendar
#from functools import partial

matplotlib.use("Qt5Agg")
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure



from PyQt5.QtWidgets import QLabel



def get_total_pc_uptime():
    boot_time = datetime.fromtimestamp(psutil.boot_time())
    return datetime.now() - boot_time

def get_total_tracked_time():
    total_seconds = 0
    try:
        with open(CSV_FILE, mode="r", newline="") as file:
            reader = csv.DictReader(file)
            for row in reader:
                try:
                    start_str = f"{row['Date Opened']} {row['Time Opened']}"
                    end_str = f"{row['Date Closed']} {row['Time Closed']}"
                    start_time = datetime.strptime(start_str, "%Y-%m-%d %H:%M:%S")
                    end_time = datetime.strptime(end_str, "%Y-%m-%d %H:%M:%S")
                    total_seconds += (end_time - start_time).total_seconds()
                except:
                    continue
    except Exception as e:
        print(f"[ERROR] Failed to read CSV for total time: {e}")
    return timedelta(seconds=int(total_seconds))


from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt
import psutil
from datetime import datetime, timedelta


class StatsScreen(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout()

        # Title
        title = QLabel("Statistics Summary")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: bold; margin: 10px;")
        layout.addWidget(title)

        stats = self.compute_stats()

        for label, value in stats.items():
            row = QLabel(f"{label}: {value}")
            row.setStyleSheet("font-size: 16px; margin: 4px 10px;")
            layout.addWidget(row)

        # Back button
        back_button = QPushButton("Back to Main Menu")
        back_button.setStyleSheet("""
            QPushButton {
                background-color: #007bff;
                color: black;
                font-size: 16px;
                padding: 10px;
                border-radius: 10px;
                margin-top: 20px;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
        """)
        back_button.setCursor(Qt.PointingHandCursor)
        back_button.clicked.connect(self.back_to_main_menu)
        layout.addWidget(back_button, alignment=Qt.AlignCenter)
        layout.addStretch()
        self.setLayout(layout)

    def compute_stats(self):
        from collections import defaultdict

        stats = {
            "Total Apps Tracked": "N/A",
            "Total Usage Time": "N/A",
            "Most Used App": "N/A",
            "Average Daily Usage": "N/A",
            "Longest Session": "N/A",
            "Least Used App": "N/A"
        }

        try:
            with open(CSV_FILE, mode="r", newline="") as file:
                reader = csv.DictReader(file)
                app_durations = defaultdict(float)
                session_lengths = []
                days = set()

                for row in reader:
                    try:
                        start_str = f"{row['Date Opened']} {row['Time Opened']}"
                        end_str = f"{row['Date Closed']} {row['Time Closed']}"
                        start_time = datetime.strptime(start_str, "%m/%d/%Y %I:%M:%S %p")
                        end_time = datetime.strptime(end_str, "%m/%d/%Y %I:%M:%S %p")
                        duration = (end_time - start_time).total_seconds()
                        if duration <= 0:
                            continue

                        app_name = normalize_app_name(row["Process Name"])
                        app_durations[app_name] += duration
                        session_lengths.append(duration)
                        days.add(start_time.date())
                    except:
                        continue

                if app_durations:
                    total_usage = sum(app_durations.values())
                    most_used = max(app_durations.items(), key=lambda x: x[1])
                    least_used = min((x for x in app_durations.items() if x[1] > 0), key=lambda x: x[1])

                    stats["Total Apps Tracked"] = str(len(app_durations))
                    stats["Total Usage Time"] = str(timedelta(seconds=int(total_usage)))
                    stats["Most Used App"] = most_used[0].title()
                    stats["Least Used App"] = least_used[0].title()
                    stats["Average Daily Usage"] = str(timedelta(seconds=int(total_usage / max(1, len(days)))))
                    stats["Longest Session"] = str(timedelta(seconds=int(max(session_lengths))))
                else:
                    stats = {k: "No Data" for k in stats}
        except Exception as e:
            print(f"[ERROR] Stats computation failed: {e}")
            stats = {k: "Error" for k in stats}

        return stats

    def back_to_main_menu(self):
        self.parent().parent().animate_screen_transition(target_index=0, direction="right")







class ClickableLabel(QLabel):
    def __init__(self, text="", parent=None, on_click=None):
        super().__init__(text, parent)
        self.on_click = on_click
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, event):
        if self.on_click:
            self.on_click(event)
        event.accept()



###############################################################################
# Utility Functions & Global Variables
###############################################################################

def normalize_app_name(name):
    """Normalize application name for consistent lookups."""
    if not isinstance(name, str):
        print(f"[ERROR] normalize_app_name received a non-string: {name} ({type(name)})")
        return ""
    return name.strip().lower()


TOP_N = 10  # Show the top N applications by default

FAVORITE_APPLICATIONS = {
    normalize_app_name("chrome.exe"): {"display_name": "Google Chrome", "category": "system"},
    normalize_app_name("steam.exe"): {"display_name": "Steam", "category": "games"},
    normalize_app_name("discord.exe"): {"display_name": "Discord", "category": "media"},
    normalize_app_name("spotify.exe"): {"display_name": "Spotify", "category": "system"},
    normalize_app_name("explorer.exe"): {"display_name": "File Explorer", "category": "system"},
    normalize_app_name("r5apex_dx12.exe"): {"display_name": "Apex Legends", "category": "games"},
    normalize_app_name("PlanetCoaster2.exe"): {"display_name": "Planet Coaster 2", "category": "games"},
    normalize_app_name("rocketleague.exe"): {"display_name": "Rocket League", "category": "games"},
    normalize_app_name("Taskmgr.exe"): {"display_name": "Task Manager", "category": "system"},
    normalize_app_name("pycharm64.exe"): {"display_name": "PyCharm", "category": "work"},
    normalize_app_name("valorant.exe"): {"display_name": "Valorant", "category": "games"},
}

CATEGORY_COLORS = {
    "games": "#d45a5a",
    "media": "#4fa3d5",
    "entertainment": "#f3c677",
    "work": "#e77f24",
    "system": "#a6a6a6",
}

PROCESS_CATEGORIES = {
    "steam.exe": "Games",
    "discord.exe": "Entertainment",
    "spotify.exe": "Media",
    "explorer.exe": "System",
    "pycharm64.exe": "Work",
}

# Paths and Lock
CSV_FILE = "process_tracking.csv"
LOCK_FILE = CSV_FILE + ".lock"

# List of processes to monitor
PROCESSES_TO_TRACK = [
    "chrome.exe", "steam.exe", "Discord.exe", "msedge.exe", "explorer.exe", "Spotify.exe",
    "OneDrive.exe", "valorant.exe", "javaw.exe", "NZXT CAM.exe", "NVIDIA Overlay.exe",
    "pycharm64.exe", "Taskmgr.exe", "r5apex_dx12.exe", "PlanetCoaster2.exe", "rocketleague.exe"
]

# Precompute application colors
APPLICATION_COLORS = {
    process: CATEGORY_COLORS.get(category.lower(), "gray")
    for process, category in PROCESS_CATEGORIES.items()
}

# Track all active processes
active_processes = {}
active_processes_lock = Lock()


###############################################################################
# CSV Initialization
###############################################################################

def initialize_csv():
    """Ensure the CSV file exists (or warn if not)."""
    if not os.path.exists(CSV_FILE):
        print(f"CSV file '{CSV_FILE}' does not exist. Ensure the tracking script is running.")
    else:
        print(f"CSV file '{CSV_FILE}' found and ready for reading.")


###############################################################################
# Process Tracking (runs in the background)
###############################################################################

def track_all_processes():
    """Tracks all running processes and aggregates them by time."""
    global active_processes
    with active_processes_lock:
        for process in psutil.process_iter(['name', 'create_time']):
            try:
                process_name = process.info['name']
                process_start_time = process.info['create_time']
                if not process_name or process_name == "System Idle Process":
                    continue

                normalized_name = normalize_app_name(process_name)
                if normalized_name not in active_processes:
                    active_processes[normalized_name] = {
                        'start_time': datetime.fromtimestamp(process_start_time),
                    }
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue


def read_csv_for_calendar():
    """
    Read process data from CSV + combine with currently running processes.
    Return a dictionary: { date_obj: { process_name: { "hours": float, "times": [(start, end), ...] } } }
    """
    day_data = defaultdict(lambda: defaultdict(lambda: {"hours": 0, "times": []}))

    # Read CSV for historical data
    try:
        with open(CSV_FILE, mode="r", newline="") as file:
            reader = csv.DictReader(file)
            valid_rows = [
                row for row in reader
                if row["Date Opened"] != "-" and row["Time Opened"] != "-"
                   and row["Date Closed"] != "-" and row["Time Closed"] != "-"
            ]
            for row in valid_rows:
                try:
                    process_name = normalize_app_name(row["Process Name"])
                    date_opened = row["Date Opened"].strip()
                    time_opened = row["Time Opened"].strip()
                    date_closed = row["Date Closed"].strip()
                    time_closed = row["Time Closed"].strip()

                    start_dt = datetime.strptime(f"{date_opened} {time_opened}", "%m/%d/%Y %I:%M:%S %p")
                    end_dt = datetime.strptime(f"{date_closed} {time_closed}", "%m/%d/%Y %I:%M:%S %p")
                    if end_dt < start_dt:
                        end_dt += timedelta(days=1)

                    current_day = start_dt
                    while current_day.date() <= end_dt.date():
                        session_start = max(start_dt, datetime(current_day.year, current_day.month, current_day.day))
                        session_end = min(end_dt,
                                          datetime(current_day.year, current_day.month, current_day.day, 23, 59, 59))
                        session_duration = (session_end - session_start).total_seconds() / 3600

                        day_data[current_day.date()][process_name]["hours"] += session_duration
                        day_data[current_day.date()][process_name]["times"].append(
                            (session_start.time(), session_end.time())
                        )
                        current_day += timedelta(days=1)
                except Exception:
                    # Skipping invalid row
                    pass
    except Exception as e:
        print(f"[ERROR] Failed to read CSV file: {e}")

    # Add live process data
    try:
        with active_processes_lock:
            for process_name, info in active_processes.items():
                start_time = info.get('start_time')
                end_time = datetime.now()
                current_day = start_time.date()
                while current_day <= end_time.date():
                    session_start = max(start_time, datetime(current_day.year, current_day.month, current_day.day))
                    session_end = min(end_time,
                                      datetime(current_day.year, current_day.month, current_day.day, 23, 59, 59))
                    session_duration = (session_end - session_start).total_seconds() / 3600

                    day_data[current_day][process_name]["hours"] += session_duration
                    day_data[current_day][process_name]["times"].append(
                        (session_start.time(), session_end.time())
                    )
                    current_day += timedelta(days=1)
    except Exception as e:
        print(f"[ERROR] Failed to add live process data: {e}")

    return day_data


###############################################################################
# Graph Screen
###############################################################################

class GraphScreen(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(self.styleSheet() + """
            QScrollBar:vertical, QScrollBar:horizontal {
                cursor: pointer;
            }
        """)

        layout = QVBoxLayout(self)

        # Title Label
        title_label = QLabel("Application Usage Graph")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: black; margin: 10px 0;")
        layout.addWidget(title_label)

        # Graph Canvas
        self.canvas = FigureCanvas(Figure(figsize=(10, 6)))
        self.canvas.figure.set_facecolor("#f4f1e6")  # Match background
        self.axes = self.canvas.figure.add_subplot(111)
        self.axes.set_facecolor("#e2e8dc")  # Muted green background
        self.axes.tick_params(axis="x", colors="#3a3a3a", rotation=30, labelsize=10)
        self.axes.tick_params(axis="y", colors="#3a3a3a")
        self.canvas.figure.tight_layout(pad=2.0)
        layout.addWidget(self.canvas, stretch=1)

        # Button Row
        button_layout = QHBoxLayout()

        # Sorting Dropdown
        self.sorting_dropdown = QComboBox()
        self.sorting_dropdown.addItems(["Sort by Name", "Sort by Duration", "Sort by Category"])
        self.sorting_dropdown.currentIndexChanged.connect(self.plot_graph)
        button_layout.addWidget(self.sorting_dropdown)
        self.sorting_dropdown.setStyleSheet("""
            QComboBox {
                font-size: 16px;
                padding: 6px 10px;
                border-radius: 8px;
                background-color: #f4f1e6;
                color: black;
                border: 1px solid #ccc;
            }

            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border-left: 1px solid #ccc;
            }

            QComboBox::down-arrow {
                image: url(:/qt-project.org/styles/commonstyle/images/arrow-down.png);
                width: 12px;
                height: 12px;
            }

            QComboBox QAbstractItemView {
                border: 1px solid #ccc;
                border-radius: 6px;
                selection-background-color: #d5e8ff;
                background-color: #ffffff;
                font-size: 14px;
            }

            QComboBox QAbstractItemView QScrollBar:vertical {
                background: transparent;
                width: 8px;
            }

            QComboBox QAbstractItemView QScrollBar::handle:vertical {
                background: rgba(100, 100, 100, 0.4);
                border-radius: 4px;
            }

            QComboBox QAbstractItemView QScrollBar::handle:vertical:hover {
                background: rgba(100, 100, 100, 0.6);
            }

            QComboBox QAbstractItemView QScrollBar::add-line:vertical,
            QComboBox QAbstractItemView QScrollBar::sub-line:vertical,
            QComboBox QAbstractItemView QScrollBar::add-page:vertical,
            QComboBox QAbstractItemView QScrollBar::sub-page:vertical {
                background: none;
                height: 0px;
            }
        """)

        self.sorting_dropdown.setCursor(Qt.PointingHandCursor)

        # Toggle System Processes
        self.toggle_button = QPushButton("Show All Applications")
        self.toggle_button.setStyleSheet(
            "background-color: #03DAC6; color: black; font-size: 14px; padding: 8px 20px; border-radius: 5px;"
        )
        self.toggle_button.clicked.connect(self.toggle_application_view)
        button_layout.addWidget(self.toggle_button, alignment=Qt.AlignLeft)


        # Back Button
        back_button = QPushButton("Back to Main Menu")
        back_button.setStyleSheet("""
                    QPushButton {
                        background-color: #007aff;
                        color: white;
                        font-size: 16px;
                        padding: 12px 24px;
                        border-radius: 12px;
                    }
                    QPushButton:hover {
                        background-color: #005fdd;
                    }
                """)
        # back_button.setStyleSheet("""
        #     background-color: #007d9c;
        #     color: white;
        #     padding: 8px;
        #     font-size: 16px;
        #     border-radius: 5px;
        # """)

        self.toggle_button.setCursor(Qt.PointingHandCursor)
        self.sorting_dropdown.setCursor(Qt.PointingHandCursor)
        back_button.setCursor(Qt.PointingHandCursor)

        back_button.clicked.connect(self.back_to_main)
        button_layout.addWidget(back_button, alignment=Qt.AlignRight)

        layout.addLayout(button_layout)

        self.show_all = False  # Default to showing only favorite applications
        self.setLayout(layout)

    def showEvent(self, event):
        """Re-plot the graph when the screen is displayed."""
        self.plot_graph()
        super().showEvent(event)

    def plot_graph(self):
        try:
            self.axes.clear()
            day_data = read_csv_for_calendar()

            programs, durations, colors, categories = [], [], [], []
            session_counts, avg_session_lengths, longest_sessions, shortest_sessions = [], [], [], []

            sort_by = self.sorting_dropdown.currentText()

            if self.show_all:
                # Show all applications
                for _, app_data in day_data.items():
                    for app_name, app_details in app_data.items():
                        total_duration = app_details.get("hours", 0)
                        session_count = len(app_details.get("times", []))
                        avg_session_length = total_duration / session_count if session_count else 0

                        session_lengths = [
                            (datetime.combine(datetime.today(), end) - datetime.combine(datetime.today(),
                                                                                        start)).total_seconds()
                            for start, end in app_details.get("times", [])
                        ]
                        longest_session = max(session_lengths, default=0)
                        shortest_session = min(session_lengths, default=0)

                        app_info = FAVORITE_APPLICATIONS.get(normalize_app_name(app_name),
                                                             {"display_name": app_name, "category": "system"})
                        display_name = app_info["display_name"]
                        category = app_info["category"]
                        color = CATEGORY_COLORS.get(category, "gray")

                        programs.append(display_name)
                        durations.append(total_duration)
                        colors.append(color)
                        categories.append(category)
                        session_counts.append(session_count)
                        avg_session_lengths.append(avg_session_length)
                        longest_sessions.append(longest_session)
                        shortest_sessions.append(shortest_session)

            else:
                # Show favorite applications only
                for fav_app, fav_info in FAVORITE_APPLICATIONS.items():
                    total_duration = 0
                    session_count = 0
                    session_lengths = []

                    for _, app_data in day_data.items():
                        if fav_app in app_data:
                            details = app_data[fav_app]
                            total_duration += details.get("hours", 0)
                            session_count += len(details.get("times", []))
                            for start, end in details.get("times", []):
                                session_lengths.append(
                                    (datetime.combine(datetime.today(), end)
                                     - datetime.combine(datetime.today(), start)).total_seconds()
                                )

                    if total_duration > 0:
                        avg_session_length = total_duration / session_count if session_count else 0
                        longest_session = max(session_lengths, default=0)
                        shortest_session = min(session_lengths, default=0)

                        display_name = fav_info["display_name"]
                        category = fav_info["category"]
                        color = CATEGORY_COLORS.get(category, "gray")

                        programs.append(display_name)
                        durations.append(total_duration)
                        colors.append(color)
                        categories.append(category)
                        session_counts.append(session_count)
                        avg_session_lengths.append(avg_session_length)
                        longest_sessions.append(longest_session)
                        shortest_sessions.append(shortest_session)

            # Sorting
            zipped_data = list(zip(programs, durations, colors, categories, session_counts,
                                   avg_session_lengths, longest_sessions, shortest_sessions))
            if sort_by == "Sort by Name":
                zipped_data.sort(key=lambda x: x[0])  # program name
            elif sort_by == "Sort by Duration":
                zipped_data.sort(key=lambda x: x[1], reverse=True)  # duration
            elif sort_by == "Sort by Category":
                zipped_data.sort(key=lambda x: x[3])  # category

            if zipped_data:
                (programs, durations, colors, categories,
                 session_counts, avg_session_lengths,
                 longest_sessions, shortest_sessions) = zip(*zipped_data)

                bars = self.axes.bar(programs, durations, color=colors, alpha=0.8, width=0.6)
                self.axes.set_xlabel("Applications", color="#3a3a3a", fontsize=12)
                self.axes.set_ylabel("Hours", color="#3a3a3a", fontsize=12)
                self.axes.set_title("Total Time Spent on Applications", color="#3a3a3a", fontsize=14)
                self.axes.tick_params(axis="x", colors="#3a3a3a", rotation=30, labelsize=10)
                self.axes.tick_params(axis="y", colors="#3a3a3a")
                self.axes.grid(color='gray', linestyle='--', linewidth=0.5, alpha=0.7)

                if sort_by == "Sort by Category":
                    legend_labels = {val: key.capitalize() for key, val in CATEGORY_COLORS.items()}
                    self.axes.legend(
                        handles=[
                            matplotlib.patches.Patch(color=color, label=label)
                            for color, label in legend_labels.items()
                        ],
                        loc="upper right",
                        fontsize=10,
                        facecolor="white",
                        edgecolor="white",
                    )

                # Hover annotation
                hover_annotation = self.axes.annotate(
                    "",
                    xy=(0, 0),
                    xytext=(10, 10),
                    textcoords="offset points",
                    bbox=dict(boxstyle="round,pad=0.3", fc="black", alpha=0.7),
                    color="white",
                    fontsize=10,
                    arrowprops=dict(arrowstyle="->", color="white"),
                )
                hover_annotation.set_visible(False)

                def on_hover(event):
                    for bar, program, duration, s_count, avg_s_len, long_sess, short_sess in zip(
                            bars, programs, durations, session_counts, avg_session_lengths,
                            longest_sessions, shortest_sessions):
                        if bar.contains(event)[0]:
                            # Convert durations to readable h/m/s
                            total_seconds = int(duration * 3600)
                            hours, remainder = divmod(total_seconds, 3600)
                            minutes, seconds = divmod(remainder, 60)

                            avg_seconds = int(avg_s_len * 3600)
                            avg_hours, avg_rem = divmod(avg_seconds, 3600)
                            avg_minutes, avg_seconds = divmod(avg_rem, 60)

                            long_hours, long_rem = divmod(int(long_sess), 3600)
                            long_minutes, long_seconds = divmod(long_rem, 60)

                            short_hours, short_rem = divmod(int(short_sess), 3600)
                            short_minutes, short_seconds = divmod(short_rem, 60)

                            hover_annotation.xy = (bar.get_x() + bar.get_width() / 2, bar.get_height())
                            hover_annotation.set_text(
                                f"{program}\n"
                                f"Time: {hours}h {minutes}m {seconds}s\n"
                                f"Sessions: {s_count}\n"
                                f"Avg Session: {avg_hours}h {avg_minutes}m {avg_seconds}s\n"
                                f"Longest Session: {long_hours}h {long_minutes}m {long_seconds}s\n"
                                f"Shortest Session: {short_hours}h {short_minutes}m {short_seconds}s"
                            )
                            hover_annotation.set_visible(True)
                            self.canvas.draw_idle()
                            return
                    hover_annotation.set_visible(False)
                    self.canvas.draw_idle()

                self.canvas.mpl_connect("motion_notify_event", on_hover)
            else:
                self.axes.text(
                    0.5, 0.5, "No Data Available", color="white",
                    ha="center", va="center", fontsize=14, transform=self.axes.transAxes
                )

            self.canvas.draw_idle()

        except Exception as e:
            print(f"[ERROR] Failed to plot graph: {e}")

    def toggle_application_view(self):
        """Toggle between showing all applications and favorite applications only."""
        if not self.show_all:
            msg_box = QMessageBox()
            msg_box.setIcon(QMessageBox.Warning)
            msg_box.setWindowTitle("Warning")
            msg_box.setText("Are you sure you want to load this? It might crash.")
            msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            msg_box.setDefaultButton(QMessageBox.No)
            if msg_box.exec_() == QMessageBox.No:
                return
        self.show_all = not self.show_all
        self.toggle_button.setText(
            "Show Favorite Applications" if self.show_all else "Show All Applications"
        )
        self.plot_graph()

    def back_to_main(self):
        """Navigate back to the main menu."""
        # Same style as used in your other classes
        self.parent().parent().animate_screen_transition(target_index=0, direction="right")

    def animate_screen_transition(self, target_index, direction):
        pass


###############################################################################
# Calendar Screen
###############################################################################

# # Updated to only read CSV once per refresh to speed things up
# from PyQt5.QtWidgets import (
#     QWidget, QVBoxLayout, QLabel, QPushButton, QGridLayout, QScrollArea,
#     QComboBox, QFrame, QHBoxLayout, QScrollBar, QSpacerItem, QSizePolicy
# )
# from PyQt5.QtCore import Qt
# import calendar
# from datetime import date
#
# from PyQt5.QtWidgets import (
#     QWidget, QVBoxLayout, QLabel, QPushButton, QGridLayout, QScrollArea,
#     QComboBox, QFrame, QHBoxLayout, QSpacerItem, QSizePolicy
# )
# from PyQt5.QtCore import Qt
# import calendar
# from datetime import date

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QGridLayout, QScrollArea,
    QComboBox, QFrame, QHBoxLayout, QSizePolicy, QSpacerItem
)
from PyQt5.QtCore import Qt
import calendar
from datetime import date


class CalendarScreen(QWidget):
    def back_to_main_menu(self):
        """Navigate back to the main menu with animation."""
        self.parent().parent().animate_screen_transition(target_index=0, direction="right")

    def handle_label_click(self, process_name, details, event):
        self.display_process_details(process_name, details, event)

    def display_process_details(self, process_name, details, event):
        sessions = details.get("times", [])
        total_time = details.get("hours", 0)
        session_count = len(sessions)
        avg_session_length = total_time / session_count if session_count else 0

        session_lengths = [
            (datetime.combine(date.today(), end) - datetime.combine(date.today(), start)).total_seconds()
            for start, end in sessions
        ]
        longest_session = max(session_lengths, default=0)
        shortest_session = min(session_lengths, default=0)
        most_recent_end = max((end for _, end in sessions), default=None)

        def format_seconds(secs):
            hours = int(secs) // 3600
            minutes = (int(secs) % 3600) // 60
            seconds = int(secs) % 60
            return f"{hours}h {minutes}m {seconds}s"

        msg = (
            f"{process_name}\n"
            f"Total Time: {total_time:.2f} hours\n"
            f"Sessions: {session_count}\n"
            f"Avg Session: {avg_session_length:.2f} hours\n"
            f"Longest Session: {format_seconds(longest_session)}\n"
            f"Shortest Session: {format_seconds(shortest_session)}\n"
            f"Most Recent Session End: {most_recent_end.strftime('%H:%M:%S') if most_recent_end else 'N/A'}"
        )
        QMessageBox.information(self, f"Details for {process_name}", msg)

    def __init__(self, stacked_widget):
        super().__init__()
        self.stacked_widget = stacked_widget
        self.show_system_processes = False
        self.sort_by = None
        self.sort_desc = False
        self.day_data = {}  # Stores CSV data
        self.current_year = date.today().year
        self.current_month = date.today().month  # Default to current month
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout()
        self.setLayout(main_layout)

        # Title
        self.title_label = QLabel("Application Activity Overview")
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: black;")
        main_layout.addWidget(self.title_label)


        # Month Selection Dropdown
        self.month_selector = QComboBox()
        self.month_selector.addItems([f"{calendar.month_name[m]} {self.current_year}" for m in range(1, 13)])
        self.month_selector.setCurrentIndex(self.current_month - 1)
        self.month_selector.currentIndexChanged.connect(self.update_selected_month)
        self.month_selector.setStyleSheet("""
            QComboBox {
                font-size: 16px;
                padding: 6px 10px;
                border-radius: 8px;
                background-color: #f4f1e6;
                color: black;
                border: 1px solid #ccc;
            }

            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border-left: 1px solid #ccc;
            }

            QComboBox::down-arrow {
                image: url(:/qt-project.org/styles/commonstyle/images/arrow-down.png);
                width: 12px;
                height: 12px;
            }

            QComboBox QAbstractItemView {
                border: 1px solid #ccc;
                border-radius: 6px;
                selection-background-color: #d5e8ff;
                background-color: #ffffff;
                font-size: 14px;
            }

            QComboBox QAbstractItemView QScrollBar:vertical {
                background: transparent;
                width: 8px;
            }

            QComboBox QAbstractItemView QScrollBar::handle:vertical {
                background: rgba(100, 100, 100, 0.4);
                border-radius: 4px;
            }

            QComboBox QAbstractItemView QScrollBar::handle:vertical:hover {
                background: rgba(100, 100, 100, 0.6);
            }

            QComboBox QAbstractItemView QScrollBar::add-line:vertical,
            QComboBox QAbstractItemView QScrollBar::sub-line:vertical,
            QComboBox QAbstractItemView QScrollBar::add-page:vertical,
            QComboBox QAbstractItemView QScrollBar::sub-page:vertical {
                background: none;
                height: 0px;
            }
        """)
        self.month_selector.setCursor(Qt.PointingHandCursor)
        main_layout.addWidget(self.month_selector)

        # Buttons row
        buttons_layout = QHBoxLayout()

        # Refresh
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setStyleSheet("background-color: #007d9c; color: white; font-size: 14px; padding: 8px 20px; border-radius: 16px;")
        self.refresh_button.clicked.connect(self.populate_calendar)
        self.refresh_button.setCursor(Qt.PointingHandCursor)
        self.refresh_button.setStyleSheet("""
            QPushButton {
                background-color: #007aff;
                color: white;
                font-size: 16px;
                padding: 12px 24px;
                border-radius: 12px;
            }
            QPushButton:hover {
                background-color: #005fdd;
            }
        """)

        #buttons_layout.addWidget(self.refresh_button)

        # Show System
        self.show_system_button = QPushButton("Show System Processes")
        self.show_system_button.setStyleSheet("background-color: #007d9c; color: white; font-size: 14px; padding: 8px 20px; border-radius: 16px;")
        self.show_system_button.clicked.connect(self.toggle_system_processes)
        self.show_system_button.setCursor(Qt.PointingHandCursor)
        self.show_system_button.setStyleSheet("""
                    QPushButton {
                        background-color: #007aff;
                        color: white;
                        font-size: 16px;
                        padding: 12px 24px;
                        border-radius: 12px;
                    }
                    QPushButton:hover {
                        background-color: #005fdd;
                    }
                """)
        #buttons_layout.addWidget(self.show_system_button)

        # Back to Main Menu
        back_button = QPushButton("Back to Main Menu")
        back_button.setStyleSheet("background-color: #007d9c; color: white; font-size: 14px; padding: 8px 20px; border-radius: 16px;")
        back_button.clicked.connect(self.back_to_main_menu)
        back_button.setCursor(Qt.PointingHandCursor)
        back_button.setStyleSheet("""
                    QPushButton {
                        background-color: #007aff;
                        color: white;
                        font-size: 16px;
                        padding: 12px 24px;
                        border-radius: 12px;
                    }
                    QPushButton:hover {
                        background-color: #005fdd;
                    }
                """)
        #buttons_layout.addWidget(back_button)

        # Ensure equal width with expanding policy and layout stretch
        for button in [self.refresh_button, self.show_system_button, back_button]:
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            buttons_layout.addWidget(button, stretch=1)


        main_layout.addLayout(buttons_layout)

        # **Scrollable Calendar Container**

        self.scroll_area = QScrollArea()
        self.scroll_area.setStyleSheet("""
            QScrollBar:vertical, QScrollBar:horizontal {
                background: transparent;
                width: 8px;
                height: 8px;
                cursor: pointer;
            }

            QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
                background: rgba(100, 100, 100, 0.4);
                border-radius: 4px;
                min-height: 20px;
                min-width: 20px;
            }

            QScrollBar::handle:hover {
                background: rgba(100, 100, 100, 0.6);
            }

            QScrollBar::add-line, QScrollBar::sub-line {
                height: 0px;
                width: 0px;
                background: none;
            }

            QScrollBar::add-page, QScrollBar::sub-page {
                background: none;
            }
        """)

        self.scroll_area.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_area.setWidget(self.scroll_content)
        main_layout.addWidget(self.scroll_area)

        # Calendar grid inside the scroll area
        self.calendar_grid = QGridLayout()
        self.calendar_grid.setSpacing(5)
        self.scroll_layout.addLayout(self.calendar_grid)

        # Allow grid stretching
        for i in range(7):
            self.calendar_grid.setColumnStretch(i, 1)

        # Initial populate
        self.populate_calendar()

    def update_selected_month(self):
        """Updates the calendar when the dropdown selection changes."""
        selected_text = self.month_selector.currentText()
        self.current_month = list(calendar.month_name).index(selected_text.split()[0])
        self.populate_calendar()

    def toggle_system_processes(self):
        """Toggles the visibility of system processes in the calendar."""
        self.show_system_processes = not self.show_system_processes
        self.show_system_button.setText(
            "Hide System Processes" if self.show_system_processes else "Show System Processes"
        )
        self.populate_calendar()

    def get_calendar_layout(self, year, month):
        """Fixes the incorrect start days & ensures the calendar aligns properly."""
        cal = calendar.Calendar(firstweekday=6)  # Sunday as the first day
        month_days = [(day, (weekday + 1) % 7) for day, weekday in cal.itermonthdays2(year, month)]
        return [(day, weekday) for day, weekday in month_days if day != 0]

    def populate_calendar(self):
        """Refreshes the calendar grid & ensures proper alignment."""
        self.day_data = read_csv_for_calendar()
        year, month = self.current_year, self.current_month
        calendar_layout = self.get_calendar_layout(year, month)

        # Clear old widgets
        while self.calendar_grid.count():
            item = self.calendar_grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        # Month Header
        month_label = QLabel(f"{calendar.month_name[month]} {year}")
        month_label.setAlignment(Qt.AlignCenter)
        month_label.setStyleSheet("font-size: 18px; font-weight: bold; color: black; margin: 10px 0;")
        self.calendar_grid.addWidget(month_label, 0, 0, 1, 7)  # Span across all 7 columns

        # Day-of-week headers
        days_of_week = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        for i, day in enumerate(days_of_week):
            header_label = QLabel(day)
            header_label.setAlignment(Qt.AlignCenter)
            header_label.setStyleSheet("font-size: 14px; font-weight: bold; color: black;")
            self.calendar_grid.addWidget(header_label, 1, i)

        row = 2
        for day, weekday in calendar_layout:
            day_widget = QFrame()
            day_widget.setStyleSheet("border: 1px solid #6b8f71; background-color: #cfe8cf; border-radius: 8px;")
            # Muted green
            day_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            day_widget.setMinimumSize(140, 140)  # Set a standard size

            day_layout = QVBoxLayout()
            day_layout.setContentsMargins(5, 5, 5, 5)

            # Day label
            day_label = QLabel(f"{day}")
            day_label.setAlignment(Qt.AlignCenter)
            day_label.setStyleSheet("background-color: #ADD8E6; font-size: 16px; font-weight: bold; color: black;")
            day_layout.addWidget(day_label)

            # **Scrollable area for process list**
            scroll_area = QScrollArea()
            scroll_area.setObjectName("dayScrollArea")
            scroll_area.setStyleSheet("""
                QScrollBar:vertical, QScrollBar:horizontal {
                    background: transparent;
                    width: 8px;
                    height: 8px;
                }

                QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
                    background: rgba(100, 100, 100, 0.4);
                    border-radius: 4px;
                    min-height: 20px;
                    min-width: 20px;
                }

                QScrollBar::handle:hover {
                    background: rgba(100, 100, 100, 0.6);
                }

                QScrollBar::add-line, QScrollBar::sub-line {
                    height: 0px;
                    width: 0px;
                    background: none;
                }

                QScrollBar::add-page, QScrollBar::sub-page {
                    background: none;
                }
            """)

            scroll_area.setWidgetResizable(True)
            scroll_content = QWidget()
            scroll_layout = QVBoxLayout(scroll_content)
            scroll_content.setLayout(scroll_layout)
            scroll_area.setWidget(scroll_content)

            # **Populate only favorite applications initially**
            process_info = self.day_data.get(date(year, month, day), {})
            if process_info:
                for process_name, details in process_info.items():
                    total_time = details.get("hours", 0)
                    normalized_name = normalize_app_name(process_name)

                    # Show only favorite applications on launch
                    if normalized_name in FAVORITE_APPLICATIONS or self.show_system_processes:
                        if normalized_name in FAVORITE_APPLICATIONS:
                            category = FAVORITE_APPLICATIONS[normalized_name]["category"]
                            display_name = FAVORITE_APPLICATIONS[normalized_name]["display_name"]
                        else:
                            category = "system"
                            display_name = process_name

                        color = CATEGORY_COLORS.get(category, "gray")

                        process_label = ClickableLabel(
                            f"{display_name}: {total_time:.2f}h",
                            on_click=lambda event, name=display_name, det=details: self.handle_label_click(name, det,
                                                                                                           event)
                        )
                        process_label.setStyleSheet(
                            f"background-color: {color}; color: black; padding: 3px; border-radius: 5px;"
                        )

                        scroll_layout.addWidget(process_label)

            # Add scrolling for overflowing content
            day_layout.addWidget(scroll_area)

            # Attach layout to widget
            day_widget.setLayout(day_layout)
            self.calendar_grid.addWidget(day_widget, row, weekday)

            if weekday == 6:
                row += 1  # Move to next row after Saturday


###############################################################################
# Main Menu
###############################################################################

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QGraphicsColorizeEffect
from PyQt5.QtCore import QTimer, QPropertyAnimation, QEasingCurve, QPoint


from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt, QTimer


class MainMenu(QWidget):
    def __init__(self, stacked_widget, parent=None):
        super().__init__(parent)
        self.stacked_widget = stacked_widget

        self.setStyleSheet(self.styleSheet() + """
            QScrollArea#dayScrollArea {
                background: transparent;
            }

            QScrollArea#dayScrollArea QScrollBar:vertical,
            QScrollArea#dayScrollArea QScrollBar:horizontal,
            QScrollBar:vertical,
            QScrollBar:horizontal {
                background: transparent;
                width: 8px;
                height: 8px;
            }

            QScrollBar::handle:vertical,
            QScrollBar::handle:horizontal {
                background: rgba(100, 100, 100, 0.4);
                border-radius: 4px;
                min-height: 20px;
                min-width: 20px;
            }

            QScrollBar::handle:vertical:hover,
            QScrollBar::handle:horizontal:hover {
                background: rgba(100, 100, 100, 0.6);
            }

            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                height: 0px;
                width: 0px;
                background: none;
            }

            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical,
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
                background: none;
            }
        """)

        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        # 🌈 Rainbow Title Label
        self.rainbow_label = QLabel()
        self.rainbow_label.setAlignment(Qt.AlignCenter)
        self.rainbow_label.setStyleSheet("font-weight: bold; font-size: 28px; margin: 20px 0;")
        self.layout.addWidget(self.rainbow_label)

        self.rainbow_text = "Welcome to AppTime"
        self.rainbow_base_hue = 0

        def update_rainbow_text():
            html = ""
            for i, char in enumerate(self.rainbow_text):
                hue = (self.rainbow_base_hue + i * 15) % 360
                html += f'<span style="color: hsl({hue}, 100%, 50%)">{char}</span>'
            self.rainbow_label.setText(f"<html><div>{html}</div></html>")
            self.rainbow_base_hue = (self.rainbow_base_hue + 5) % 360

        self.rainbow_timer = QTimer(self)
        self.rainbow_timer.timeout.connect(update_rainbow_text)
        self.rainbow_timer.start(50)

        # 🧭 Navigation Buttons
        button_configs = [
            ("Application Time Graph", "#007bff", "#0056b3", self.open_graph_screen),
            ("Calendar View", "#28a745", "#1e7e34", self.open_calendar_screen),
            ("View Stats", "#ffc107", "#e0a800", self.open_stats_screen),
            ("Minimize to Tray", "#dc3545", "#b02a37", self.minimize_to_tray),
        ]

        for label, color, hover_color, handler in button_configs:
            button = QPushButton(label)
            button.setStyleSheet(f"""
                QPushButton {{
                    background-color: {color};
                    color: black;
                    font-size: 16px;
                    padding: 10px;
                    border-radius: 10px;
                    margin: 5px 0;
                }}
                QPushButton:hover {{
                    background-color: {hover_color};
                }}
            """)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(handler)
            self.layout.addWidget(button)

        self.layout.addStretch()

    def open_graph_screen(self):
        self.parent().parent().animate_screen_transition(target_index=1, direction="left")

    def open_calendar_screen(self):
        self.parent().parent().animate_screen_transition(target_index=2, direction="left")

    def open_stats_screen(self):
        self.parent().parent().animate_screen_transition(target_index=3, direction="left")

    def minimize_to_tray(self):
        self.parent().parent().hide()

    #METHOD TO HELP ANIMATE_SCREEN_TRANSITION (TG)
    def animate_screen_transition(self, target_index, direction):
        pass


###############################################################################
# Main Window
###############################################################################

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Software Tracker")
        self.setGeometry(100, 100, 1200, 800)
        self.setStyleSheet("background-color: #fff8dc; color: black;")

        self.stacked_widget = QStackedWidget(self)
        self.setCentralWidget(self.stacked_widget)

        # Screens
        self.main_menu = MainMenu(self.stacked_widget)
        self.graph_screen = GraphScreen(self.stacked_widget)
        self.calendar_screen = CalendarScreen(self.stacked_widget)
        self.stats_screen = StatsScreen(self.stacked_widget)

        # Add screens to the stack
        self.stacked_widget.addWidget(self.main_menu)
        self.stacked_widget.addWidget(self.graph_screen)
        self.stacked_widget.addWidget(self.calendar_screen)
        self.stacked_widget.addWidget(self.stats_screen)

        self.init_tray()

    def init_tray(self):
        # Your system tray logic (if any)
        pass

    def animate_screen_transition(self, target_index, direction):
    #def animate_screen_transition(self, target_index, direction):
        current_index = self.stacked_widget.currentIndex()
        if current_index == target_index:
            return

        #offset = self.stacked_widget.width()
        next_widget = self.stacked_widget.widget(target_index)
        next_widget.setVisible(True)
        next_widget.raise_()

        #start_pos = QPoint(offset, 0) if direction == "left" else QPoint(-offset, 0)
        self.stacked_widget.setCurrentWidget(next_widget)



###############################################################################
# Main Entry
###############################################################################

def main():
    initialize_csv()

    # Start the background process tracking thread
    tracking_thread = Thread(target=track_all_processes, daemon=True)
    tracking_thread.start()

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
