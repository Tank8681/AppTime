import psutil
import time
import csv
from datetime import datetime

# Path to the CSV file
CSV_FILE = "process_tracking.csv"

# List of processes to monitor
PROCESSES_TO_TRACK = ["chrome.exe", "steam.exe", "Discord.exe", "msedge.exe", "explorer.exe", "Spotify.exe", "OneDrive.exe"]

# Dictionary to track process start times
active_processes = {}


# Initialize CSV file with headers if it doesn't exist
def initialize_csv():
    try:
        with open(CSV_FILE, mode='x', newline='') as file:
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
            current_processes = {proc.info['name']: proc for proc in psutil.process_iter(['name'])}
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
    with open(CSV_FILE, mode='a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([
            process_name,
            time_opened.date(),
            time_closed.date(),
            time_opened.time(),
            time_closed.time(),
            round(duration, 2)
        ])


if __name__ == "__main__":
    initialize_csv()
    print("Tracking processes... Press Ctrl+C to stop.")
    track_processes()
