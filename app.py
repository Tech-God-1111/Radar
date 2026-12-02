from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

try:
    import serial
    from serial.tools import list_ports
except ImportError:  # Dashboard can still run without pyserial installed.
    serial = None
    list_ports = None

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
app = Flask(__name__, static_folder=None)

lock = threading.Lock()
state = {
    "connected": False,
    "port": os.getenv("RADAR_SERIAL_PORT", ""),
    "baud": int(os.getenv("RADAR_BAUD", "115200")),
    "zones": [False, False, False, False],
    "last_motion_zone": None,
    "last_motion_at": None,
    "last_seen": None,
    "message": "Waiting for Arduino",
    "source": "no-hardware",
}
stop_event = threading.Event()


def apply_sensor_packet(packet: dict) -> None:
    """Accept newline-delimited JSON from the Arduino."""
    values = packet.get("pir")
    if not isinstance(values, list):
        return
    cleaned = [bool(v) for v in values[:4]]
    cleaned += [False] * (4 - len(cleaned))
    now = datetime.now(timezone.utc).isoformat()
    active = [i + 1 for i, value in enumerate(cleaned) if value]
    with lock:
        state["zones"] = cleaned
        state["last_seen"] = now
        state["connected"] = True
        state["source"] = "arduino"
        state["message"] = "Arduino data received"
        if active:
            state["last_motion_zone"] = active[-1]
            state["last_motion_at"] = now


def serial_worker() -> None:
    if serial is None:
        with lock:
            state["message"] = "Install requirements to enable USB serial"
        return
    while not stop_event.is_set():
        port = os.getenv("RADAR_SERIAL_PORT", state["port"]).strip()
        baud = int(os.getenv("RADAR_BAUD", str(state["baud"])))
        if not port:
            time.sleep(1)
            continue
        try:
            with serial.Serial(port, baud, timeout=1) as connection:
                with lock:
                    state["connected"] = True
                    state["port"] = port
                    state["baud"] = baud
                    state["message"] = f"Connected to {port}"
                while not stop_event.is_set():
                    line = connection.readline().decode("utf-8", errors="ignore").strip()
                    if not line:
                        continue
                    try:
                        packet = json.loads(line)
                        apply_sensor_packet(packet)
                    except (json.JSONDecodeError, TypeError):
                        with lock:
                            state["message"] = f"Serial received non-JSON data: {line[:80]}"
        except Exception as exc:
            with lock:
                state["connected"] = False
                state["message"] = f"Serial unavailable: {exc}"
            time.sleep(2)


@app.get("/")
def index():
    return send_from_directory(WEB, "index.html")


@app.get("/api/status")
def status():
    with lock:
        snapshot = dict(state)
        snapshot["zones"] = list(state["zones"])
    snapshot["ports"] = [p.device for p in list_ports.comports()] if list_ports else []
    return jsonify(snapshot)


@app.post("/api/demo")
def demo():
    """Manual test endpoint; does not represent real sensor readings."""
    payload = request.get_json(silent=True) or {}
    zone = payload.get("zone")
    if not isinstance(zone, int) or not 1 <= zone <= 4:
        return jsonify({"error": "zone must be an integer from 1 to 4"}), 400
    now = datetime.now(timezone.utc).isoformat()
    with lock:
        zones = [False] * 4
        zones[zone - 1] = True
        state.update({
            "zones": zones,
            "last_motion_zone": zone,
            "last_motion_at": now,
            "last_seen": now,
            "source": "demo",
            "message": "Demo event (not live hardware)",
        })
    return jsonify({"ok": True})


@app.get("/health")
def health():
    return jsonify({"ok": True, "service": "radar-room-tracker"})


if __name__ == "__main__":
    worker = threading.Thread(target=serial_worker, daemon=True)
    worker.start()
    app.run(host="127.0.0.1", port=int(os.getenv("RADAR_PORT", "5000")), debug=False, threaded=True)
