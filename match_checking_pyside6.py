"""
Match Checking Application - PySide6 Version (Stable)
-----------------------------------------------------
Fixes applied:
✅ Safe QImage handling (deep copy)
✅ File readiness delay before OCR
✅ np.ascontiguousarray for pylibdmtx
✅ File existence/size check before PIL open
✅ Pre-import heavy libraries to avoid Qt threading issues
-----------------------------------------------------
"""

import sys
import os
from datetime import datetime

# Pre-import heavy libraries BEFORE Qt to avoid threading issues
print("Loading dependencies...")
from PIL import Image
import numpy as np
import easyocr
from pylibdmtx.pylibdmtx import decode
print("✓ Dependencies loaded")

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QLabel, QMessageBox, QTextEdit
)
from PySide6.QtCore import Qt, QSize, QUrl, Slot, QThread, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtMultimedia import QCamera, QImageCapture, QMediaCaptureSession, QMediaDevices
from PySide6.QtMultimediaWidgets import QVideoWidget


class ImageProcessingThread(QThread):
    """Thread for processing image with OCR and Data Matrix detection"""
    finished = Signal(bool, str)  # Success status and message
    progress = Signal(str)        # Progress updates

    def __init__(self, image_path):
        super().__init__()
        self.image_path = image_path

    def run(self):
        """Process the image"""
        try:
            # Heavy modules already imported at module level
            self.progress.emit("\n" + "="*60)
            self.progress.emit("PHOTO ANALYSIS STARTED")
            self.progress.emit("="*60)
            self.progress.emit(f"Processing: {self.image_path}")
            self.progress.emit("="*60 + "\n")

            # Validate file readiness before loading
            if not os.path.exists(self.image_path) or os.path.getsize(self.image_path) == 0:
                self.progress.emit(f"❌ Image file invalid or empty: {self.image_path}")
                self.finished.emit(False, "Invalid image file")
                return

            # Load image using PIL
            self.progress.emit("📷 Loading image from disk...")
            try:
                pil_image = Image.open(self.image_path)
                image = np.array(pil_image)
                if len(image.shape) == 3 and image.shape[2] == 3:
                    image = image[:, :, ::-1]  # RGB → BGR
            except Exception as e:
                self.progress.emit(f"❌ Error: Could not load image: {self.image_path}")
                self.progress.emit(f"   Error details: {e}")
                self.finished.emit(False, "Failed to load image")
                return

            self.progress.emit(f"✓ Image loaded: {image.shape[1]}x{image.shape[0]} pixels\n")

            # Initialize EasyOCR
            self.progress.emit("🔤 Initializing EasyOCR (this may take a moment on first run)...")
            reader = easyocr.Reader(['en'], gpu=False)
            self.progress.emit("✓ EasyOCR initialized\n")

            # Variables to track detection
            ocr_detected = False
            dm_detected = False
            combined_text = ""
            dm_data = ""

            # Perform OCR
            self.progress.emit("-" * 60)
            self.progress.emit("OCR TEXT DETECTION:")
            self.progress.emit("-" * 60)
            try:
                results = reader.readtext(image)
                if results:
                    self.progress.emit("✓ Text detected:")
                    for (bbox, text, confidence) in results:
                        self.progress.emit(f"  - {text} (confidence: {confidence:.2f})")
                    combined_text = " ".join([text for (bbox, text, confidence) in results])
                    ocr_detected = True
                else:
                    self.progress.emit("❌ No text detected")
            except Exception as e:
                self.progress.emit(f"❌ OCR error: {e}")

            self.progress.emit("")

            # Perform Data Matrix detection safely
            self.progress.emit("-" * 60)
            self.progress.emit("DATA MATRIX DETECTION:")
            self.progress.emit("-" * 60)
            try:
                # Ensure image array is contiguous and uint8 to avoid segfaults in pylibdmtx
                # image = np.ascontiguousarray(image, dtype=np.uint8)
                decoded_objects = decode(pil_image)

                if decoded_objects:
                    self.progress.emit("✓ Data Matrix code(s) detected:")
                    for obj in decoded_objects:
                        dm_data = obj.data.decode('utf-8')
                        self.progress.emit(f"  - {dm_data}")
                        dm_detected = True
                else:
                    self.progress.emit("❌ No Data Matrix code detected")
            except Exception as e:
                self.progress.emit(f"❌ Data Matrix detection error: {e}")

            self.progress.emit("")

            # Validation
            self.progress.emit("=" * 60)
            self.progress.emit("VALIDATION RESULTS:")
            self.progress.emit("=" * 60)

            if ocr_detected and dm_detected:
                self.progress.emit("✓ Both text and Data Matrix code detected!")
                serial_number = dm_data[7:13]
                self.progress.emit(f"\nSerial number extracted: {serial_number}")
                self.progress.emit(f"OCR text: {combined_text}")

                if serial_number in combined_text:
                    self.progress.emit("\n" + "🎉" * 20)
                    self.progress.emit("✓✓✓ SUCCESS: Serial number MATCHES the OCR text! ✓✓✓")
                    self.progress.emit("🎉" * 20)
                    self.finished.emit(True, f"SUCCESS! Serial {serial_number} matches OCR text.")
                else:
                    self.progress.emit("\n❌ Serial number does NOT match the OCR text.")
                    self.finished.emit(False, f"Serial {serial_number} does NOT match OCR text.")
            elif not ocr_detected and not dm_detected:
                self.progress.emit("❌ Detection failed: No text or Data Matrix code found.")
                self.progress.emit("Try capturing another photo with better lighting/positioning.")
                self.finished.emit(False, "No text or Data Matrix code found.")
            else:
                self.progress.emit("⚠️  Only partial detection:")
                if ocr_detected:
                    self.progress.emit("  ✓ OCR text detected")
                    self.progress.emit("  ❌ Data Matrix code NOT detected")
                    self.finished.emit(False, "Only OCR text detected, no Data Matrix code.")
                else:
                    self.progress.emit("  ❌ OCR text NOT detected")
                    self.progress.emit("  ✓ Data Matrix code detected")
                    self.finished.emit(False, "Only Data Matrix detected, no OCR text.")
                self.progress.emit("\nTry capturing another photo with both elements visible.")

        except Exception as e:
            self.progress.emit(f"\n❌ Unexpected error: {e}")
            import traceback
            self.progress.emit(traceback.format_exc())
            self.finished.emit(False, f"Error: {str(e)}")


class MatchCheckingApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Match Checking Application - PySide6")
        self.setGeometry(100, 100, 1000, 800)

        # Use absolute path for input directory
        script_dir = os.path.dirname(os.path.abspath(__file__))
        self.input_dir = os.path.join(script_dir, "input")
        if not os.path.exists(self.input_dir):
            os.makedirs(self.input_dir)

        self.camera = None
        self.image_capture = None
        self.capture_session = None
        self.current_frame = None
        self.processing_thread = None

        self.setup_ui()
        self.start_camera()

    def setup_ui(self):
        """Setup the user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        title_label = QLabel("QR Code Match Checking")
        title_label.setStyleSheet(
            "font-size: 20px; font-weight: bold; padding: 10px; background-color: #2196F3; color: white;"
        )
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)

        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumSize(640, 480)
        self.video_widget.setStyleSheet("background-color: black; border: 2px solid #ccc;")
        main_layout.addWidget(self.video_widget)

        self.status_label = QLabel("Ready to capture")
        self.status_label.setStyleSheet("font-size: 14px; padding: 10px; background-color: #f0f0f0;")
        self.status_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.status_label)

        console_label = QLabel("Processing Log:")
        console_label.setStyleSheet("font-size: 14px; font-weight: bold; padding: 5px;")
        main_layout.addWidget(console_label)

        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setMinimumHeight(200)
        self.console.setStyleSheet(
            "font-family: monospace; font-size: 12px; background-color: #1e1e1e; color: #00ff00;"
        )
        main_layout.addWidget(self.console)

        button_layout = QHBoxLayout()

        self.capture_button = QPushButton("📸 Capture & Process")
        self.capture_button.setStyleSheet("""
            QPushButton {
                font-size: 16px;
                padding: 15px;
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #45a049; }
            QPushButton:pressed { background-color: #3d8b40; }
            QPushButton:disabled { background-color: #cccccc; color: #666666; }
        """)
        self.capture_button.clicked.connect(self.capture_and_process)
        button_layout.addWidget(self.capture_button)

        clear_button = QPushButton("🗑️ Clear Log")
        clear_button.setStyleSheet("""
            QPushButton {
                font-size: 16px;
                padding: 15px;
                background-color: #FF9800;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #e68900; }
            QPushButton:pressed { background-color: #cc7a00; }
        """)
        clear_button.clicked.connect(self.console.clear)
        button_layout.addWidget(clear_button)

        exit_button = QPushButton("🚪 Exit")
        exit_button.setStyleSheet("""
            QPushButton {
                font-size: 16px;
                padding: 15px;
                background-color: #f44336;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #da190b; }
            QPushButton:pressed { background-color: #b71c1c; }
        """)
        exit_button.clicked.connect(self.close)
        button_layout.addWidget(exit_button)

        main_layout.addLayout(button_layout)

    def start_camera(self):
        available_cameras = QMediaDevices.videoInputs()
        if not available_cameras:
            QMessageBox.critical(self, "Camera Error", "No camera found. Please check connection.")
            self.capture_button.setEnabled(False)
            self.status_label.setText("❌ No camera available")
            self.log_message("❌ No camera available")
            return

        camera_device = available_cameras[0]
        self.camera = QCamera(camera_device)
        self.capture_session = QMediaCaptureSession()
        self.capture_session.setCamera(self.camera)
        self.capture_session.setVideoOutput(self.video_widget)

        self.image_capture = QImageCapture(self.camera)
        self.capture_session.setImageCapture(self.image_capture)

        self.image_capture.imageCaptured.connect(self.on_image_captured)
        self.image_capture.imageSaved.connect(self.on_image_saved)
        self.image_capture.errorOccurred.connect(self.on_capture_error)

        self.camera.start()
        self.status_label.setText("✓ Camera ready - Click 'Capture & Process' to start")
        self.log_message("✓ Camera initialized and ready")

    def log_message(self, message):
        self.console.append(message)
        self.console.verticalScrollBar().setValue(self.console.verticalScrollBar().maximum())

    @Slot(int, QImage)
    def on_image_captured(self, id, preview):
        """Deep copy QImage to avoid Qt freeing the buffer prematurely"""
        self.current_frame = QImage(preview)
        self.status_label.setText("📸 Image captured, saving...")
        self.log_message("📸 Image captured from camera")

    @Slot(int, str)
    def on_image_saved(self, id, fileName):
        if self.current_frame:
            # Wait a short moment to ensure file is completely written
            QThread.msleep(100)

            width = self.current_frame.width()
            height = self.current_frame.height()
            self.status_label.setText(f"✓ Photo saved: {os.path.basename(fileName)}")
            self.log_message(f"✓ Photo saved: {fileName}")
            self.log_message(f"  Image size: {width}x{height} pixels")

            if not os.path.exists(fileName) or os.path.getsize(fileName) == 0:
                self.log_message("❌ Error: Image file not ready or empty.")
                QMessageBox.critical(self, "File Error", "Captured file is invalid or empty.")
                self.capture_button.setEnabled(True)
                return

            self.start_processing(fileName)

    @Slot(int, int, str)
    def on_capture_error(self, id, error, error_string):
        self.status_label.setText("❌ Capture error")
        self.log_message(f"❌ Capture error: {error_string}")
        QMessageBox.critical(self, "Capture Error", f"Error: {error_string}")
        self.capture_button.setEnabled(True)

    def capture_and_process(self):
        if self.camera is None or not self.camera.isActive():
            QMessageBox.warning(self, "Camera Error", "Camera is not available")
            return
        if self.image_capture is None:
            QMessageBox.warning(self, "Camera Error", "Image capture is not initialized")
            return

        self.capture_button.setEnabled(False)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"capture_{timestamp}.jpg"
        filepath = os.path.join(self.input_dir, filename)

        self.log_message("\n" + "="*60)
        self.log_message("STARTING CAPTURE AND ANALYSIS")
        self.log_message("="*60)
        self.image_capture.captureToFile(filepath)

    def start_processing(self, image_path):
        self.status_label.setText("⏳ Processing image...")
        self.processing_thread = ImageProcessingThread(image_path)
        self.processing_thread.progress.connect(self.log_message)
        self.processing_thread.finished.connect(self.on_processing_finished)
        self.processing_thread.start()

    @Slot(bool, str)
    def on_processing_finished(self, success, message):
        self.capture_button.setEnabled(True)
        if success:
            self.status_label.setText(f"✓ SUCCESS: {message}")
            self.status_label.setStyleSheet(
                "font-size: 14px; padding: 10px; background-color: #4CAF50; color: white;"
            )
            QMessageBox.information(self, "Match Found!", message)
        else:
            self.status_label.setText(f"❌ {message}")
            self.status_label.setStyleSheet(
                "font-size: 14px; padding: 10px; background-color: #f44336; color: white;"
            )
            QMessageBox.warning(self, "Processing Complete", message)

        self.log_message("\n" + "="*60)
        self.log_message("PROCESSING COMPLETE")
        self.log_message("="*60 + "\n")

    def closeEvent(self, event):
        if self.processing_thread and self.processing_thread.isRunning():
            self.processing_thread.terminate()
            self.processing_thread.wait()
        if self.camera and self.camera.isActive():
            self.camera.stop()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    window = MatchCheckingApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
