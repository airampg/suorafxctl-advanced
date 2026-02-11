# Roccat Suora FX Control (Advanced RGB Edition)

Unlock full per-key and per-row RGB lighting control for your Roccat Suora FX keyboard. 

This project is an evolution of the [original suorafxctl](https://github.com/wolf2789/suorafxctl) by **wolf2789**. While the original tool focused on standard effects, this edition leverages reverse-engineered USB protocol findings to allow complete programmatic control over every LED on the board.

---

## 🚀 Key Features

- **Per-Row Control**: Set any of the 6 physical rows to a custom color.
- **Per-Key Control**: Target any of the 128 internal memory indices for individual key customization.
- **State Persistence**: Your custom colors are saved in a local configuration file and persist between calls.
- **ISO Support**: Includes mapping corrections for ISO (Tall Enter) keyboard layouts.
- **Direct Mode**: Bypasses standard firmware effects to give you raw access to the RGB grid.

---

## 🚀 Installation & Setup

### 1. Prerequisites
- **Python 3.x**
- **libusb-1.0** (Required for `libusb1` Python wrapper)
  - **Windows**: Use [Zadig](https://zadig.akeo.ie/) to install the `WinUSB` driver for **Interface 3** of your Roccat Suora FX.
  - **Linux**: Install via your package manager (e.g., `sudo apt install libusb-1.0-0-dev`).

### 2. Clone the Repository
```bash
git clone https://github.com/airampg/suorafxctl-advanced.git
cd suorafxctl-advanced
```

### 3. Setup Virtual Environment (Recommended)
```bash
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install libusb1
```

---

## 🛠️ Usage

### Installation
Ensure you have `libusb` and `libusb1` for Python installed.

### Basic Commands

**Set a Row to a Color:**
(Rows 0 to 5, where 0 is the Top/F-key row)
```powershell
python suorafxctl.py --row 0 255 0 0
```

**Set a Specific Key to a Color:**
(Example: Setting the ESC key at index 5 to White)
```powershell
python suorafxctl.py --key 5 255 255 255
```

**Stealth Mode (All Black):**
```powershell
python suorafxctl.py --all-black
```

**Reset to Factory Defaults:**
```powershell
python suorafxctl.py --reset
```

---

## 🧪 Advanced Research & Tools

This repository includes a `tools/` directory containing the diagnostic scripts used to reverse-engineer the keyboard's protocol.

- `key_locator.py`: A utility to pulse specific memory indices, helping you map keys on different regional layouts.
- `grid_diagnostic.py`: Verifies the physical-to-memory grid mapping.

---

## 📜 Credits & Background

- **Original Author**: [wolf2789](https://github.com/wolf2789) (Original communication logic and base CLI).
- **RGB Enhancement**: Reverse-engineered and implemented by deciphering the 64-byte `HID INTERRUPT OUT` protocol and the `0xFF - sum(data)` checksum algorithm.

---

## ⚠️ Disclaimer
This is an experimental tool based on reverse-engineering. Use at your own risk. It has been tested on Roccat Suora FX (ISO and ANSI variants).
