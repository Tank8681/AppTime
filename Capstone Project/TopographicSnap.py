import sys
import random
import requests
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QWidget,
    QPushButton, QLabel, QSlider, QMessageBox
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from io import BytesIO

GOOGLE_ELEVATION_API_KEY = "AIzaSyAg5JlwEWliCKrReuNwdKbcO7BPmiaiKVY"  # ⚠️ Replace with a real API key

# Focus on mountainous regions to reduce failed attempts
MOUNTAINOUS_REGIONS = [
    (27, 88),    # Himalayas
    (46, -121),  # Cascades
    (37, -119),  # Sierra Nevada
    (45, 7),     # Alps
    (-32, -70),  # Andes
    (40, -106),  # Rockies
]

class LocationWorker(QThread):
    location_ready = pyqtSignal(tuple)

    def run(self):
        print("[Worker] Starting to find a valid mountain view location...")
        while True:
            base_lat, base_lng = random.choice(MOUNTAINOUS_REGIONS)
            lat = round(random.uniform(base_lat - 1, base_lat + 1), 6)
            lng = round(random.uniform(base_lng - 1, base_lng + 1), 6)
            print(f"[Worker] Trying coordinates: {lat}, {lng}")
            offset_lat = lat + random.uniform(-0.05, 0.05)
            offset_lng = lng + random.uniform(-0.05, 0.05)

            elev_url = f"https://maps.googleapis.com/maps/api/elevation/json?locations={lat},{lng}|{offset_lat},{offset_lng}&key={GOOGLE_ELEVATION_API_KEY}"
            try:
                elev_response = requests.get(elev_url)
                elev_data = elev_response.json()
                if "results" in elev_data and len(elev_data["results"]) == 2:
                    elev1 = elev_data["results"][0]["elevation"] * 3.28084
                    elev2 = elev_data["results"][1]["elevation"] * 3.28084
                    if abs(elev2 - elev1) < 1000:
                        continue
                else:
                    continue
            except:
                continue

            metadata_url = f"https://maps.googleapis.com/maps/api/streetview/metadata?location={lat},{lng}&key={GOOGLE_ELEVATION_API_KEY}"
            try:
                metadata_response = requests.get(metadata_url)
                metadata = metadata_response.json()
                if metadata.get("status") == "OK":
                    print("[Worker] Found valid imagery!")
                    self.location_ready.emit((lat, lng, offset_lat, offset_lng))
                    return
            except:
                continue

class MountainGuessGame(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Peak Drop Guess")
        self.setGeometry(100, 100, 1000, 800)
        self.setStyleSheet("background-color: #1c1c1e; color: white;")

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)

        self.layout = QVBoxLayout()

        self.image_label = QLabel("Loading image...")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumHeight(400)
        self.layout.addWidget(self.image_label)

        self.slider_label = QLabel("Guess the vertical drop (feet): 0")
        self.slider_label.setStyleSheet("font-size: 20px; padding: 10px; color: #ffffff;")

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 30000)
        self.slider.setStyleSheet("""
            QSlider::handle { background-color: #0a84ff; border-radius: 12px; height: 24px; width: 24px; }
            QSlider::groove:horizontal { height: 8px; background: #444; border-radius: 4px; }
            QSlider::sub-page:horizontal { background: #0a84ff; border-radius: 4px; }
        """)
        self.slider.valueChanged.connect(
            lambda: self.slider_label.setText(f"Guess the vertical drop (feet): {self.slider.value()}")
        )

        self.submit_button = QPushButton("Submit Guess")
        self.submit_button.setStyleSheet("font-size: 16px; padding: 10px; background-color: #0a84ff; color: white; border-radius: 8px;")
        self.submit_button.clicked.connect(self.submit_guess)

        self.layout.addWidget(self.slider_label)
        self.layout.addWidget(self.slider)
        self.layout.addWidget(self.submit_button)
        self.central_widget.setLayout(self.layout)

        self.score = 0
        self.round = 0
        self.max_rounds = 5

        self.slider.setEnabled(False)
        self.submit_button.setEnabled(False)
        self.start_location_thread()

    def start_location_thread(self):
        self.image_label.setText("Finding mountain view... please wait.")
        self.worker = LocationWorker()
        self.worker.location_ready.connect(self.start_round)
        self.worker.start()

    def start_round(self, location):
        self.round += 1
        self.setWindowTitle(f"Peak Drop Guess - Round {self.round}/{self.max_rounds}")
        self.current_location = location
        self.show_street_view(*location[:2])
        self.get_elevations()
        self.slider.setEnabled(True)
        self.submit_button.setEnabled(True)

    def show_street_view(self, lat, lng):
        static_url = f"https://maps.googleapis.com/maps/api/streetview?size=800x400&location={lat},{lng}&fov=90&heading=0&pitch=0&key={GOOGLE_ELEVATION_API_KEY}"
        try:
            response = requests.get(static_url)
            image_data = BytesIO(response.content)
            pixmap = QPixmap()
            pixmap.loadFromData(image_data.read())
            self.image_label.setPixmap(pixmap)
        except Exception as e:
            self.image_label.setText("Failed to load image.")
            print("Error loading street view image:", e)

    def get_elevations(self):
        lat1, lng1, lat2, lng2 = self.current_location
        url = f"https://maps.googleapis.com/maps/api/elevation/json?locations={lat1},{lng1}|{lat2},{lng2}&key={GOOGLE_ELEVATION_API_KEY}"
        try:
            response = requests.get(url)
            data = response.json()
            if "results" in data and len(data["results"]) == 2:
                self.camera_elevation = data["results"][0]["elevation"] * 3.28084
                self.peak_elevation = data["results"][1]["elevation"] * 3.28084
        except Exception as e:
            print("Error fetching elevation data:", e)
            self.camera_elevation = 0
            self.peak_elevation = 0

    def submit_guess(self):
        guess = self.slider.value()
        actual_drop = max(0, self.peak_elevation - self.camera_elevation)
        error = abs(actual_drop - guess)
        round_score = max(0, int(1000 - error / 2))
        self.score += round_score

        msg = QMessageBox()
        msg.setWindowTitle("Result")
        msg.setText(f"Your guess: {guess:.0f} ft\n"
                    f"Actual drop: {actual_drop:.0f} ft\n"
                    f"Error: {error:.0f} ft\n"
                    f"Round Score: {round_score}\n"
                    f"Total Score: {self.score}")
        msg.exec_()

        if self.round < self.max_rounds:
            self.slider.setEnabled(False)
            self.submit_button.setEnabled(False)
            self.start_location_thread()
        else:
            self.end_game()

    def end_game(self):
        msg = QMessageBox()
        msg.setWindowTitle("Game Over")
        msg.setText(f"Game complete!\nFinal Score: {self.score} out of {self.max_rounds * 1000}")
        msg.exec_()
        self.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MountainGuessGame()
    window.show()
    sys.exit(app.exec_())
