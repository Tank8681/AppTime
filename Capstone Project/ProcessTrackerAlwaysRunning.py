import psutil
import csv
from datetime import datetime
from threading import Lock
import time
import threading
import pystray
from pystray import Icon, MenuItem
from PIL import Image, ImageDraw

# Path to the CSV file
CSV_FILE = "process_tracking.csv"

# Lock for thread-safe CSV access
csv_lock = Lock()

# Dictionary to track active processes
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


# Write process data to the CSV file safely
def log_to_csv(process_name, time_opened, time_closed, duration):
    with csv_lock:
        with open(CSV_FILE, mode="a", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([
                process_name,
                time_opened.strftime("%m/%d/%Y"),  # Format date as MM/DD/YYYY
                time_closed.strftime("%m/%d/%Y"),  # Format date as MM/DD/YYYY
                time_opened.strftime("%I:%M:%S %p"),  # Format time as HH:MM:SS AM/PM
                time_closed.strftime("%I:%M:%S %p"),  # Format time as HH:MM:SS AM/PM
                round(duration, 2)  # Round duration to 2 decimal places
            ])


# Monitor and log all running processes continuously
def track_all_processes():
    try:
        while True:
            current_processes = {proc.info["name"].lower(): proc for proc in
                                 psutil.process_iter(["name", "create_time"])}

            # Check for newly started processes
            for process_name, proc in current_processes.items():
                if process_name not in active_processes:
                    # Process started
                    start_time = datetime.fromtimestamp(proc.info["create_time"])
                    active_processes[process_name] = start_time
                    print(f"{process_name} started at {start_time}")

            # Check for stopped processes
            for process_name in list(active_processes.keys()):
                if process_name not in current_processes:
                    # Process stopped
                    time_opened = active_processes.pop(process_name)
                    time_closed = datetime.now()
                    duration = (time_closed - time_opened).total_seconds() / 3600
                    log_to_csv(process_name, time_opened, time_closed, duration)
                    print(f"{process_name} stopped at {time_closed}, Duration: {round(duration, 2)} hours")

            # Sleep for a short interval before checking again
            time.sleep(1)

    except KeyboardInterrupt:
        print("Process tracking stopped.")


# Function to create a basic tray icon
import subprocess
import os

def create_tray_icon():
    icon_image = Image.new('RGB', (64, 64), color=(0, 0, 0))
    draw = ImageDraw.Draw(icon_image)
    draw.rectangle([0, 0, 64, 64], fill=(255, 0, 0))  # Red rectangle for the tray icon
    icon = Icon("Process Tracker", icon_image, "Process Tracker")

    def on_quit(icon, item):
        icon.stop()
        print("Exiting...")
        os._exit(0)  # Force exit

    def on_show_view(icon, item):
        viewer_path = os.path.join(os.path.dirname(__file__), "FinalProjectTesting23.exe")
        try:
            subprocess.Popen(viewer_path)
            print("Viewer launched.")
        except Exception as e:
            print("Error launching viewer:", e)

    icon.menu = pystray.Menu(
        MenuItem('Show View', on_show_view),
        MenuItem('Quit', on_quit)
    )

    icon.run()



# Thread to run the process tracking
def run_process_tracking():
    initialize_csv()
    print("Starting process tracking for all processes...")
    track_all_processes()


if __name__ == "__main__":
    # Run the tray icon in a separate thread
    tray_thread = threading.Thread(target=create_tray_icon, daemon=True)
    tray_thread.start()

    # Run the process tracking in the main thread
    run_process_tracking()
