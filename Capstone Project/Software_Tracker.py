import csv
import matplotlib.pyplot as plt
from collections import defaultdict
from datetime import datetime
import psutil

# Path to the CSV file
CSV_FILE = "process_tracking.csv"

# List of processes to monitor
PROCESSES_TO_TRACK = ["chrome.exe", "steam.exe", "Discord.exe", "msedge.exe", "explorer.exe", "Spotify.exe",
                      "OneDrive.exe"]


def read_csv_and_summarize():
    """Reads the CSV file and calculates total time each application was open."""
    process_durations = defaultdict(float)

    try:
        with open(CSV_FILE, mode='r') as file:
            reader = csv.DictReader(file)
            for row in reader:
                process_name = row["Process Name"]
                total_time = float(row["Total Time Active (Hours)"])
                process_durations[process_name] += total_time
    except FileNotFoundError:
        print("CSV file not found. Starting fresh.")

    return process_durations


def get_current_running_durations():
    """Calculates durations for currently running processes."""
    current_durations = {}
    now = datetime.now()

    for proc in psutil.process_iter(['name']):
        try:
            process_name = proc.info['name']
            if process_name in PROCESSES_TO_TRACK:
                # Assume the process started recently for simplicity
                start_time = proc.create_time()
                duration_seconds = (now - datetime.fromtimestamp(start_time)).total_seconds()
                current_durations[process_name] = duration_seconds / 3600  # Convert to hours
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

    return current_durations


def create_combined_graph(csv_durations, current_durations):
    """Combines CSV and current running durations and creates a bar graph."""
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


if __name__ == "__main__":
    csv_durations = read_csv_and_summarize()
    current_durations = get_current_running_durations()
    create_combined_graph(csv_durations, current_durations)
