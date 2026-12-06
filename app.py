import csv
import json
import time
from collections import deque
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import serial.tools.list_ports
import streamlit as st

from backend.csi_parser import parse_csi_line
from backend.data_collector import DataCollector
from backend.localization import LocalizationEstimator
from backend.person_detection import PersonDetection
from backend.serial_receiver import SerialReceiver
from backend.signal_processing import (
    mean_amplitude,
    moving_average,
    signal_fluctuation,
    signal_variance,
)

st.set_page_config(
    page_title="Wi-Fi CSI Localization",
    page_icon="📡",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp { background: #0b1020; color: #e6edf7; }
    [data-testid="stSidebar"] { background: #11182a; }
    </style>
    """,
    unsafe_allow_html=True,
)

DATA_DIR = Path("data")
CAL_DIR = DATA_DIR / "calibration"
CAL_DIR.mkdir(parents=True, exist_ok=True)

if "receiver" not in st.session_state:
    st.session_state.receiver = None
if "amplitudes" not in st.session_state:
    st.session_state.amplitudes = deque(maxlen=500)
if "history" not in st.session_state:
    st.session_state.history = deque(maxlen=500)
if "packet_count" not in st.session_state:
    st.session_state.packet_count = 0
if "start_time" not in st.session_state:
    st.session_state.start_time = time.time()
if "baseline" not in st.session_state:
    st.session_state.baseline = []
if "collector" not in st.session_state:
    st.session_state.collector = DataCollector()

st.title("Wi-Fi CSI Indoor Activity Monitor")
st.caption("Real ESP32 CSI data | Experimental one-receiver activity sensing")

with st.sidebar:
    st.header("Device Connection")
    ports = [port.device for port in serial.tools.list_ports.comports()]
    port = st.selectbox("COM port", ports or ["No COM port detected"])
    baud = st.number_input("Baud rate", min_value=9600, value=115200, step=9600)

    col1, col2 = st.columns(2)
    connect = col1.button("Connect", use_container_width=True)
    disconnect = col2.button("Disconnect", use_container_width=True)

    if connect:
        if port == "No COM port detected":
            st.error("Connect the ESP32 and choose a valid COM port.")
        else:
            receiver = SerialReceiver(port, int(baud))
            receiver.start()
            st.session_state.receiver = receiver
            st.session_state.start_time = time.time()

    if disconnect and st.session_state.receiver:
        st.session_state.receiver.stop()
        st.session_state.receiver = None

    receiver = st.session_state.receiver
    if receiver and receiver.connected:
        st.success("Connected")
    elif receiver and receiver.error:
        st.warning(f"Waiting: {receiver.error}")
    else:
        st.info("Not connected")

st.subheader("Project overview")
st.write(
    "This project captures Channel State Information from the Wi-Fi physical "
    "layer using an ESP32 DevKit V1. It is intended for movement/activity "
    "experiments, not as a validated 2D multi-person tracking system."
)

if receiver:
    while True:
        line = receiver.get_line()
        if line is None:
            break
        packet = parse_csi_line(line)
        if packet is None:
            continue
        packet_amplitudes = packet.amplitudes
        if packet_amplitudes:
            packet_mean = mean_amplitude(packet_amplitudes)
            st.session_state.amplitudes.append(packet_mean)
            st.session_state.history.append(
                (time.time(), packet_mean, packet.rssi)
            )
            st.session_state.packet_count += 1
            st.session_state.collector.add_packet(packet)

tabs = st.tabs([
    "CSI Monitor",
    "Calibration",
    "Activity Detection",
    "Room Visualization",
    "Experiment Results",
])

with tabs[0]:
    if st.session_state.amplitudes:
        values = list(st.session_state.amplitudes)
        filtered = moving_average(values, 5)
        fig, ax = plt.subplots(figsize=(10, 3))
        ax.plot(values, label="Packet mean amplitude", color="#58a6ff")
        ax.plot(filtered, label="Moving average", color="#f2cc60")
        ax.set_facecolor("#11182a")
        fig.patch.set_facecolor("#0b1020")
        ax.tick_params(colors="#e6edf7")
        ax.spines[:].set_color("#3d4657")
        ax.set_xlabel("Packet index", color="#e6edf7")
        ax.set_ylabel("Amplitude", color="#e6edf7")
        ax.legend()
        st.pyplot(fig)

        c1, c2, c3 = st.columns(3)
        c1.metric("Average amplitude", f"{mean_amplitude(values):.2f}")
        c2.metric("Variance", f"{signal_variance(values):.2f}")
        c3.metric("Fluctuation", f"{signal_fluctuation(values):.2f}")
    else:
        st.info("Waiting for real CSI packets from the ESP32.")

with tabs[1]:
    col1, col2 = st.columns(2)
    if col1.button("Start empty-room collection"):
        st.session_state.baseline = []
        st.session_state.collector.start("baseline_empty_room")
        st.success("Baseline collection started.")

    if col1.button("Stop collection"):
        path = st.session_state.collector.stop()
        if path:
            st.success(f"Stopped: {path}")

    if col2.button("Save current as baseline"):
        st.session_state.baseline = list(st.session_state.amplitudes)
        if st.session_state.baseline:
            baseline_path = CAL_DIR / "baseline.json"
            baseline_path.write_text(
                json.dumps(st.session_state.baseline),
                encoding="utf-8",
            )
            st.success(f"Baseline saved to {baseline_path}")
        else:
            st.warning("No amplitude samples are available yet.")

    baseline_files = sorted(CAL_DIR.glob("*.json"))
    selected = col2.selectbox(
        "Saved baseline",
        [path.name for path in baseline_files] or ["No baseline found"],
    )
    if col2.button("Load baseline") and selected != "No baseline found":
        st.session_state.baseline = json.loads(
            (CAL_DIR / selected).read_text(encoding="utf-8")
        )
        st.success("Baseline loaded.")

    st.caption("Keep the room empty during baseline collection.")

with tabs[2]:
    detector = PersonDetection(
        variance_threshold=st.slider("Variance threshold", 0.1, 200.0, 20.0),
        fluctuation_threshold=st.slider("Fluctuation threshold", 0.1, 50.0, 2.0),
    )
    if st.session_state.baseline:
        detector.calibrate(st.session_state.baseline)
    recent = list(st.session_state.amplitudes)[-50:]
    state = detector.detect(recent)
    if state.movement_detected:
        st.error(state.activity)
    else:
        st.success(state.activity)
    st.metric("Movement intensity", f"{state.intensity:.2f}")

    if st.session_state.history:
        history_df = pd.DataFrame(
            list(st.session_state.history),
            columns=["time", "amplitude", "rssi"],
        )
        fig, ax = plt.subplots(figsize=(10, 2.5))
        ax.plot(history_df["amplitude"], color="#d2a8ff")
        ax.set_facecolor("#11182a")
        fig.patch.set_facecolor("#0b1020")
        ax.tick_params(colors="#e6edf7")
        ax.spines[:].set_color("#3d4657")
        st.pyplot(fig)

with tabs[3]:
    room_width = st.number_input("Room width X (m)", 1.0, 100.0, 10.0)
    room_length = st.number_input("Room length Y (m)", 1.0, 100.0, 8.0)
    estimator = LocalizationEstimator(float(room_width), float(room_length))
    zone = estimator.estimate_zone(list(st.session_state.amplitudes)[-30:])

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.set_xlim(0, room_width)
    ax.set_ylim(0, room_length)
    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")
    ax.set_facecolor("#11182a")
    fig.patch.set_facecolor("#0b1020")
    ax.tick_params(colors="#e6edf7")
    ax.spines[:].set_color("#3d4657")
    ax.scatter([0.5], [0.5], marker="s", s=100, color="#58a6ff", label="ESP32 receiver")
    ax.scatter([room_width - 0.5], [room_length - 0.5],
               marker="^", s=100, color="#f2cc60", label="Wi-Fi transmitter")
    ax.legend(facecolor="#11182a", labelcolor="#e6edf7")
    st.pyplot(fig)
    st.info(f"{zone.description} | Zone: {zone.zone}")

with tabs[4]:
    duration = time.time() - st.session_state.start_time
    values = list(st.session_state.amplitudes)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("CSI packets", st.session_state.packet_count)
    c2.metric("Duration (s)", f"{duration:.1f}")
    c3.metric("Average amplitude", f"{mean_amplitude(values):.2f}")
    c4.metric("Variance", f"{signal_variance(values):.2f}")

    if st.session_state.collector.session_path:
        csv_path = st.session_state.collector.session_path
        if csv_path.exists():
            with csv_path.open("rb") as file:
                st.download_button(
                    "Export collected CSV",
                    data=file.read(),
                    file_name=csv_path.name,
                    mime="text/csv",
                )

time.sleep(1)
st.rerun()
