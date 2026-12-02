# Radar — Room Position Tracker

A local-first room occupancy/zone-estimation prototype using an Arduino, PIR sensors, an ESP32-CAM and a Python browser dashboard.

## What v0.1 does
- Reads up to four PIR zones from an Arduino over USB serial.
- Estimates the most recently active zone (not precise coordinates).
- Displays a configurable 2D room layout and live sensor states.
- Displays an ESP32-CAM MJPEG stream when its stream URL is configured.
- Keeps processing local; no cloud upload or video recording.

## Hardware assumptions
- Arduino Uno/Nano compatible board.
- Up to four digital PIR modules connected to D2-D5; each PIR OUT goes to its assigned pin, with common GND and suitable supply voltage.
- AI-Thinker ESP32-CAM (or adapt camera pin definitions for your board).
- Computer running the Python dashboard; Arduino connected by USB. ESP32-CAM and computer on the same Wi-Fi network.

A single PIR only indicates motion in its detection cone. For useful zone estimates, place multiple PIR sensors in separate areas. The camera stream is displayed for human inspection in this version; it is not used for automatic person identification or coordinate estimation.

## Run the dashboard
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:RADAR_SERIAL_PORT="COM3"
$env:RADAR_BAUD="115200"
python app.py
```
Open http://127.0.0.1:5000

If the serial port is omitted, the dashboard still opens in demo/no-hardware mode. Set the correct COM port for live Arduino data.

## Firmware
1. Upload `firmware/arduino/RadarPIR.ino` to the Arduino.
2. Connect PIR outputs to D2, D3, D4 and D5 (or edit the pin array).
3. Upload `firmware/esp32cam/RadarCamera.ino` to an AI-Thinker ESP32-CAM after entering Wi-Fi credentials.
4. Find the ESP32-CAM IP in its serial monitor and set the dashboard camera URL to `http://CAMERA_IP:81/stream`.

## Safety and limitations
This is an experimental occupancy-zone indicator, not a security system, medical device, or precise indoor positioning system. PIR sensors detect changes in infrared energy and can miss stationary people. Camera access is opt-in through the dashboard URL. Keep the camera on a trusted local network.

## Roadmap
- Calibrate room dimensions and sensor positions.
- Add sensor confidence/timeout tuning.
- Add optional local computer-vision tracking after hardware validation.
- Fuse visual observations with PIR zones without storing video by default.
