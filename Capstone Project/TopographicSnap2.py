import sys
import random
import requests
import time
import csv
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QWidget,
    QPushButton, QLabel, QSlider, QMessageBox, QProgressBar, QComboBox
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from io import BytesIO
import os

GOOGLE_ELEVATION_API_KEY = "AIzaSyAg5JlwEWliCKrReuNwdKbcO7BPmiaiKVY"

MOUNTAINOUS_REGIONS = [
    (25, 85), (46, -121), (37, -119), (45, 7), (-32, -70),
    (39, -106), (35, 138), (19, -99), (-6, 147), (27, 87)
]


class LocationWorker(QThread):
    location_ready = pyqtSignal(tuple)
    timeout = 30

    def __init__(self, drop_threshold):
        super().__init__()
        self.drop_threshold = drop_threshold

    def run(self):
        print("[Worker] Starting location search...")
        retry_count = 0
        start_time = time.time()
        while True:
            if time.time() - start_time > self.timeout:
                retry_count += 1
                print(f"[Worker] Timeout reached. Retrying... (attempt {retry_count})")
                start_time = time.time()
                continue
            base_lat, base_lng = random.choice(MOUNTAINOUS_REGIONS)
            lat = round(random.uniform(base_lat - 1.5, base_lat + 1.5), 6)
            lng = round(random.uniform(base_lng - 1.5, base_lng + 1.5), 6)
            offset_lat = lat + random.uniform(-0.05, 0.05)
            offset_lng = lng + random.uniform(-0.05, 0.05)

            metadata_url = f"https://maps.googleapis.com/maps/api/streetview/metadata?location={lat},{lng}&key={GOOGLE_ELEVATION_API_KEY}"
            try:
                if requests.get(metadata_url).json().get("status") != "OK": continue
            except:
                continue

            elev_url = f"https://maps.googleapis.com/maps/api/elevation/json?locations={lat},{lng}|{offset_lat},{offset_lng}&key={GOOGLE_ELEVATION_API_KEY}"
            try:
                elev_data = requests.get(elev_url).json()
                if "results" in elev_data and len(elev_data["results"]) == 2:
                    elev1 = elev_data["results"][0]["elevation"] * 3.28084
                    elev2 = elev_data["results"][1]["elevation"] * 3.28084
                    if abs(elev2 - elev1) >= self.drop_threshold:
                        self.location_ready.emit((lat, lng, offset_lat, offset_lng))
                        return
            except:
                continue


class MountainGuessGame(QMainWindow):
    def __init__(self, drop_threshold, max_range):
        super().__init__()
        self.setWindowTitle("Peak Drop Guess")
        self.setGeometry(100, 100, 1000, 800)
        self.setStyleSheet("background-color: #1c1c1e; color: white;")

        self.score = 0
        self.round = 0
        self.max_rounds = 5
        self.history = []
        self.drop_threshold = drop_threshold
        self.max_range = max_range

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout()

        self.image_label = QLabel("Loading image...")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumHeight(400)
        self.layout.addWidget(self.image_label)

        self.coords_label = QLabel("")
        self.coords_label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.coords_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setVisible(False)
        self.layout.addWidget(self.progress)

        self.slider_label = QLabel("Guess the vertical drop (feet): 0")
        self.layout.addWidget(self.slider_label)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 30000)
        self.slider.valueChanged.connect(
            lambda: self.slider_label.setText(f"Guess the vertical drop (feet): {self.slider.value()}")
        )
        self.layout.addWidget(self.slider)

        self.submit_button = QPushButton("Submit Guess")
        self.submit_button.clicked.connect(self.submit_guess)
        self.layout.addWidget(self.submit_button)

        self.central_widget.setLayout(self.layout)
        self.slider.setEnabled(False)
        self.submit_button.setEnabled(False)

        self.start_location_thread()

    def start_location_thread(self):
        self.image_label.setText("Finding mountain view... please wait.")
        self.progress.setVisible(True)
        threshold = self.drop_threshold
        self.slider.setRange(0, self.max_range)
        self.worker = LocationWorker(threshold)
        self.worker.location_ready.connect(self.start_round)
        self.worker.start()

    def start_round(self, location):
        self.progress.setVisible(False)
        if location is None:
            self.worker.start()  # Restart the search without closing
            return
        if location is None:
            self.image_label.setText("Could not find a valid mountain view. Try again.")
            return
        self.round += 1
        self.current_location = location
        self.setWindowTitle(f"Round {self.round}/{self.max_rounds}")
        self.show_street_view(*location[:2])
        self.get_elevations()
        lat, lng = location[0], location[1]
        self.coords_label.setText(f"Lat: {lat:.4f}, Lng: {lng:.4f}")
        self.slider.setEnabled(True)
        self.submit_button.setEnabled(True)

    def show_street_view(self, lat, lng):
        url = f"https://maps.googleapis.com/maps/api/streetview?size=800x400&location={lat},{lng}&fov=90&heading=0&pitch=0&key={GOOGLE_ELEVATION_API_KEY}"
        try:
            image_data = BytesIO(requests.get(url).content)
            pixmap = QPixmap()
            pixmap.loadFromData(image_data.read())
            self.image_label.setPixmap(pixmap)
            self.save_image(pixmap, self.round)
        except Exception as e:
            self.image_label.setText("Failed to load image.")

    def save_image(self, pixmap, round_number):
        if not os.path.exists("screenshots"):
            os.makedirs("screenshots")
        pixmap.save(f"screenshots/round_{round_number}.png")

    def get_elevations(self):
        lat1, lng1, lat2, lng2 = self.current_location
        url = f"https://maps.googleapis.com/maps/api/elevation/json?locations={lat1},{lng1}|{lat2},{lng2}&key={GOOGLE_ELEVATION_API_KEY}"
        try:
            data = requests.get(url).json()
            self.camera_elevation = data["results"][0]["elevation"] * 3.28084
            self.peak_elevation = data["results"][1]["elevation"] * 3.28084
        except:
            self.camera_elevation = 0
            self.peak_elevation = 0

    def submit_guess(self):
        guess = self.slider.value()
        actual = max(0, self.peak_elevation - self.camera_elevation)
        error = abs(actual - guess)
        score = max(0, int(1000 - error / 2))
        self.score += score

        lat, lng = self.current_location[0], self.current_location[1]
        self.history.append([lat, lng, guess, actual, error, score])

        QMessageBox.information(self, "Result",
                                f"Your guess: {guess:.0f} ft\nActual drop: {actual:.0f} ft\n"
                                f"Error: {error:.0f} ft\nRound Score: {score}\nTotal Score: {self.score}")

        if self.round < self.max_rounds:
            self.slider.setEnabled(False)
            self.submit_button.setEnabled(False)
            self.start_location_thread()
        else:
            self.end_game()

    def end_game(self):
        self.save_history()
        self.save_score()
        with open("leaderboard.txt", "a") as f:
            f.write(f"Score: {self.score}\n")

        QMessageBox.information(self, "Game Over",
                                f"Final Score: {self.score} / {self.max_rounds * 1000}\nHistory saved to history.csv")
        self.close()

    def save_history(self):
        with open("history.csv", "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["Latitude", "Longitude", "Guess", "Actual", "Error", "Round Score"])
            writer.writerows(self.history)

    def save_score(self):
        if not os.path.exists("leaderboard.txt"):
            with open("leaderboard.txt", "w"): pass
        scores = []
        with open("leaderboard.txt", "r") as f:
            scores = [int(line.strip().split(': ')[-1]) for line in f if line.startswith("Score")]
        scores.append(self.score)
        scores = sorted(scores, reverse=True)[:10]
        with open("leaderboard.txt", "w") as f:
            for s in scores:
                f.write(f"Score: {s}\n")


class MainMenu(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Peak Drop Guess - Main Menu")
        self.setGeometry(100, 100, 600, 400)
        self.setStyleSheet("background-color: #1c1c1e; color: white;")

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)

        self.layout = QVBoxLayout()

        self.title_label = QLabel("Select Difficulty")
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setStyleSheet("font-size: 24px; padding: 20px;")
        self.layout.addWidget(self.title_label)

        self.difficulty_combo = QComboBox()
        self.difficulty_combo.addItems(["Easy (0–1000 ft)", "Medium (1000–3000 ft)", "Hard (3000–15000 ft)"])
        self.layout.addWidget(self.difficulty_combo)

        self.start_button = QPushButton("Start Game")
        self.start_button.setStyleSheet("font-size: 18px; padding: 10px; background-color: #0a84ff; color: white;")
        self.start_button.clicked.connect(self.start_game)
        self.layout.addWidget(self.start_button)

        self.central_widget.setLayout(self.layout)

    def start_game(self):
        difficulty = self.difficulty_combo.currentText()
        if "Easy" in difficulty:
            drop_threshold = 0
            max_range = 1000
        elif "Medium" in difficulty:
            drop_threshold = 1000
            max_range = 3000
        else:
            drop_threshold = 3000
            max_range = 15000

        self.hide()
        self.game_window = MountainGuessGame(drop_threshold, max_range)
        self.game_window.show()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    menu = MainMenu()
    menu.show()
    sys.exit(app.exec_())
