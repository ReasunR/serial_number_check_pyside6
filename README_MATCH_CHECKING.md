# Match Checking Application - PySide6

A camera-based application that captures photos and automatically validates QR codes by matching Data Matrix serial numbers with OCR-detected text.

## Features

- 📸 Live camera preview
- 🔍 Automatic OCR text detection using EasyOCR
- 🔲 Data Matrix code detection and decoding
- ✅ Serial number validation between Data Matrix and printed text
- 📋 Real-time processing log console

## Prerequisites

### System Requirements

- **Python 3.12** (or compatible version)
- **macOS** (with Homebrew) or Linux
- **libdmtx** - Native library for Data Matrix code detection

### Install libdmtx

On macOS:
```bash
brew install libdmtx
```

On Linux (Ubuntu/Debian):
```bash
sudo apt-get install libdmtx0a libdmtx-dev
```

## Setup Instructions

### 1. Create Virtual Environment

```bash
# Navigate to the project directory
cd /path/to/qr_code_matching

# Create virtual environment
python3 -m venv venv
```

### 2. Activate Virtual Environment

```bash
# On macOS/Linux
source venv/bin/activate

# On Windows (if applicable)
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**Note**: The first installation may take several minutes as it downloads PyTorch, EasyOCR models, and other large dependencies.

## Running the Application

### Option 1: Using the Shell Script (Recommended)

The easiest way to run the application:

```bash
./run_match_checking_pyside6.sh
```

The script automatically:
- Activates the virtual environment
- Exports the required library path for libdmtx
- Launches the application

### Option 2: Manual Execution

If you prefer to run manually:

```bash
# Activate virtual environment
source venv/bin/activate

# Export library path for libdmtx (macOS)
export DYLD_LIBRARY_PATH=/opt/homebrew/opt/libdmtx/lib:$DYLD_LIBRARY_PATH

# For Linux, use LD_LIBRARY_PATH instead:
# export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH

# Run the application
python match_checking_pyside6.py
```

## How to Use

1. **Launch the application** - The camera preview will start automatically
2. **Position your item** - Place the item with both Data Matrix code and printed text in view
3. **Click "📸 Capture & Process"** - The app will:
   - Capture the photo
   - Save it to the `input/` directory
   - Run OCR to detect text
   - Decode the Data Matrix code
   - Validate if the serial number matches
4. **Review results** - Check the processing log console for detailed results
5. **Capture more photos** - The app stays open for multiple captures

## Troubleshooting

### App crashes after clicking capture

**Problem**: The app exits immediately after capturing a photo.

**Solution**: Make sure you've exported the library path for libdmtx:
```bash
export DYLD_LIBRARY_PATH=/opt/homebrew/opt/libdmtx/lib:$DYLD_LIBRARY_PATH
```

Or use the provided shell script which handles this automatically.

### "Can not open device no such directory" error

**Problem**: Unable to save captured images.

**Solution**: This was fixed by using absolute paths. Make sure you're using the latest version of the code.

### Camera not found

**Problem**: "No camera available" error.

**Solution**: 
- Check that a camera is connected
- Grant camera permissions to Terminal/Python in System Preferences > Privacy & Security > Camera
- Try restarting the application

### Slow first run

**Problem**: Application takes a long time to start on first run.

**Solution**: This is normal. EasyOCR downloads language models on first use (~100MB). Subsequent runs will be much faster.

## Output

- **Captured images**: Saved to `input/capture_YYYYMMDD_HHMMSS.jpg`
- **Console logs**: Displayed in real-time in the application window
- **Validation results**: Pop-up messages showing success or failure

## Technical Details

- **Camera**: Uses PySide6's QtMultimedia for cross-platform camera access
- **OCR**: EasyOCR with English language model (CPU mode)
- **Data Matrix**: pylibdmtx for decoding Data Matrix codes
- **Threading**: Processing runs in a separate QThread to keep UI responsive

## Requirements

See `requirements.txt` for complete list of Python dependencies.

Key dependencies:
- PySide6 (6.10.0) - GUI framework
- EasyOCR (1.7.1) - Text detection
- pylibdmtx (0.1.10) - Data Matrix decoding
- PyTorch (2.2.0) - Required by EasyOCR
- Pillow (10.4.0) - Image processing
- NumPy (1.26.4) - Array operations

