# Multi-Person Localization Using Wi-Fi Channel State Information (CSI)

An experimental indoor sensing project that uses real Wi-Fi Channel State
Information (CSI) captured by one ESP32 DevKit V1 and processed in Python.
The delivered software detects channel variation and activity, but it does
not claim reliable 2D localization or person counting from one receiver.

## 1. Project introduction

Wi-Fi CSI describes how an 802.11 signal changes across subcarriers while
traveling through a room. Human bodies reflect and absorb radio waves, so
movement can change CSI measurements. This project collects those changes,
stores them, compares them with an empty-room baseline, and estimates only
an activity state or an experimentally calibrated zone.

## 2. Problem statement

The goal is to explore whether a low-cost ESP32 can provide useful indoor
movement information. A single receiver has one major limitation: it usually
cannot determine a person's exact X/Y position or distinguish several people
reliably.

## 3. Objectives

- Capture real CSI data from an ESP32 DevKit V1.
- Save packets and CSI values to CSV.
- Filter amplitudes and measure variance/fluctuation.
- Calibrate against an empty room.
- Display movement status and experimental zones.
- Keep room coordinates bounded and scientifically honest.

## 4. CSI concepts

- **RSSI**: one coarse estimate of received signal strength.
- **CSI**: a vector of channel coefficients for individual subcarriers.
- **CSI amplitude**: `sqrt(real^2 + imag^2)` for each I/Q pair.
- **Subcarrier**: one narrow frequency component in an OFDM Wi-Fi channel.
- **CSI sensing**: activity inference from changes in CSI over time.

## 5. Hardware requirements

- ESP32 DevKit V1 (classic ESP32)
- USB data cable
- Laptop
- A Wi-Fi router or phone/laptop hotspot
- No additional ESP32 is required

The ESP32 operates as a station. The router or hotspot continuously sends
packets/management traffic. The ESP32 joins that network and receives CSI
through the Wi-Fi physical layer callback. A continuously transmitting
device is also useful, for example a laptop pinging the router:

```text
laptop ping -t <router-ip-address>
```

## 6. Software requirements

- Windows 10/11
- Arduino IDE 2.x
- Arduino-ESP32 board package
- Python 3.10 or newer

## 7. System architecture

```mermaid
flowchart LR
    TX[Wi-Fi Router or Laptop] -->|Wi-Fi packets| RX[ESP32 DevKit V1]
    RX -->|USB Serial CSV| PY[Python Serial Receiver]
    PY --> PA[CSI Parser]
    PA --> DC[Data Collector]
    PA --> SP[Signal Processing]
    SP --> PD[Movement Detection]
    SP --> LZ[Experimental Zone Estimation]
    DC --> CSV[Raw CSV]
    PD --> UI[Streamlit Dashboard]
    LZ --> UI
```

## 8. Arduino IDE setup

1. Install the ESP32 board package in Arduino IDE:
   **Tools > Board > Boards Manager > esp32 by Espressif Systems**.
2. Open `firmware/wifi_csi_receiver/wifi_csi_receiver.ino`.
3. Replace `YOUR_WIFI_SSID` and `YOUR_WIFI_PASSWORD`.
4. Select `ESP32 Dev Module` or the board entry matching your DevKit V1.
5. Select the ESP32 USB COM port.
6. Set upload speed, typically 115200.
7. Compile and upload.

The firmware uses ESP-IDF CSI APIs exposed by the Arduino-ESP32 core. It does
not fabricate CSI if the APIs are unavailable. API availability differs
between Arduino-ESP32 major versions, so the exact board package and core
version should be shown in Arduino IDE's compile output. If compilation
reports a CSI struct field mismatch, select an Arduino-ESP32 2.x or 3.x core
and adapt only the `wifi_csi_config_t` field names to that installed core.

## 9. Firmware serial format

CSI records use one line in this format:

```text
CSI,timestamp_ms,rssi,channel,data_rate,csi_len,value1,value2,...
```

Debug records start with `DEBUG,` and are ignored by the parser.

## 10. Python setup

From the project directory:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Run tests:

```powershell
pytest
```

Run the dashboard:

```powershell
streamlit run app.py
```

## 11. Data collection procedure

1. Connect the ESP32 and open the dashboard.
2. Select the COM port and baud rate `115200`.
3. Click **Connect**.
4. Verify that CSI packets appear in the CSI Monitor.
5. Keep one laptop or phone generating steady Wi-Fi traffic.
6. Start CSV collection from the dashboard or Python collector.

## 12. Calibration procedure

1. Leave the room empty and stop all unrelated movement.
2. Wait about 30 seconds.
3. Click **Start empty-room collection**.
4. Let CSI stabilize for at least 60 seconds.
5. Stop collection.
6. Click **Save current as baseline**.
7. Repeat movement experiments and compare against that baseline.

For a zone experiment, move to one marked floor position and collect a
session. Repeat for several positions. Any nearest-calibration estimate is
experimental and must be compared against measured ground truth.

## 13. Limitations

- One ESP32 receiver provides insufficient spatial information for reliable
  2D coordinates.
- CSI amplitude can be affected by antennas, channel, furniture, walls,
  interference, and packet rate.
- Multiple people cannot be individually distinguished reliably.
- The dashboard never invents coordinates.
- Hardware accuracy claims require controlled real-hardware measurements.

## 14. Future improvements

- Use synchronized ESP32 receivers at different room positions.
- Add antenna diversity and controlled packet transmission.
- Capture ground-truth positions with markers or a ruler.
- Train models only after collecting labeled real datasets.
- Evaluate precision and recall across rooms and people.
- Add device orientation, channel selection, and packet-rate metadata.

## 15. Hardware testing

No real hardware test is claimed until the ESP32 is available and CSI packets
are observed. Document a hardware test with:

- Arduino-ESP32 core version
- ESP32 board model
- Room dimensions
- Wi-Fi access point and channel
- Packet-generation method
- Baseline duration
- Movement positions
- CSV filenames
- Observed movement states

## 16. Project structure

```text
wifi-csi-localization/
├── firmware/wifi_csi_receiver/wifi_csi_receiver.ino
├── backend/
│   ├── serial_receiver.py
│   ├── csi_parser.py
│   ├── data_collector.py
│   ├── signal_processing.py
│   ├── person_detection.py
│   └── localization.py
├── data/{raw,processed,calibration}/
├── outputs/
├── tests/
├── app.py
├── requirements.txt
└── README.md
```
