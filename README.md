<div align="center">

# 🛡️ IoT Industrial Security System

**One ESP32-S3 camera on a 360° servo, four sensors, a buzzer, and a browser dashboard: a security post for under ₹3,000.**

[![Project site](https://img.shields.io/badge/Project_site-Open-00b8d4?style=for-the-badge&logo=googlechrome&logoColor=white)](https://soham0777.github.io/industrial-surveillance/)
![ESP32-S3](https://img.shields.io/badge/ESP32--S3-CAM-E7352C?style=for-the-badge&logo=espressif&logoColor=white)
![Arduino](https://img.shields.io/badge/Arduino-C++-00979D?style=for-the-badge&logo=arduino&logoColor=white)
![Cost](https://img.shields.io/badge/Cost-under_₹3000-success?style=for-the-badge)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

<img src="docs/media/alarm_simulation.gif" width="95%" alt="Top-down animation: the camera's view cone sweeps around the room while a person walks through the PIR zone; the alarm turns on at the PIR trigger and stays on for at least five seconds"/>

<sub>The firmware's alarm rule, animated (<a href="simulation/alarm_sim.py"><code>simulation/alarm_sim.py</code></a>). Room, intruder path, PIR range and pan speed are assumptions.</sub>

[📄 Project report](docs/Project_Report.pdf) · [🌐 Project site](https://soham0777.github.io/industrial-surveillance/) · [💻 Firmware](firmware/Project_code/Project_code.ino)

</div>

---

## 🧭 At a glance

| | |
|---|---|
| **Sees** | OV-series camera on the ESP32-S3, HVGA (480×320) MJPEG stream on port 81 |
| **Senses** | PIR motion, DHT11 temperature and humidity, LDR light level, rain sensor |
| **Moves** | Continuous-rotation servo that pans the camera through 360°, automatically or by hand |
| **Warns** | Red LED and buzzer on motion; blue LED when the system is online |
| **Talks** | Dashboard at `http://<device-ip>/` and a small REST API on port 80 |
| **Measured** (project report) | about 15 FPS video, about 200 ms latency, motion alarm in under 0.5 s, about 30 m Wi-Fi range |

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Sensors
        PIR[PIR motion<br/>GPIO 4]
        DHT[DHT11<br/>GPIO 1]
        LDR[LDR<br/>GPIO 2]
        RAIN[Rain sensor<br/>GPIO 3]
    end
    CAM[Camera] -->|MJPEG| S81[":81 /stream"]
    PIR -->|every 10 ms| AL{checkMotion}
    AL --> BZ[Buzzer GPIO 6<br/>Red LED GPIO 8]
    DHT & LDR & RAIN -->|every 2 s| API[":80 /api/sensors"]
    AL --> API
    API --> UI[Browser dashboard]
    S81 --> UI
    UI -->|/api/manual /api/auto_pan /api/speed| SERVO[360° servo GPIO 5]
    UI -->|/api/led /api/buzzer| BZ
```

## ⚙️ How it works

**Alarm.** `checkMotion()` runs every loop (about every 10 ms). When the PIR output goes high, the red LED and buzzer turn on at once. They turn off only when the PIR is low **and** at least 5 seconds have passed since that first trigger, so a brief movement still gives a full warning.

**Patrol.** At boot the servo swings left and right as a self-test, then auto-pans at speed 95 (90 = stop, higher = right, lower = left). The dashboard can stop it, steer it by hand (70 left, 110 right) or change the patrol speed.

**Offline mode.** The system waits 20 s for Wi-Fi. If the network is not there, it keeps patrolling and the local alarm keeps working; only the dashboard and stream are unavailable.

## 🔬 What the simulation shows

[`simulation/alarm_sim.py`](simulation/alarm_sim.py) runs `checkMotion()` line for line against a person walking through the room:

- The alarm turns on within one loop of the PIR trigger and holds for at least 5 s.
- **The camera does not turn toward the motion.** The PIR is fixed while the camera keeps sweeping, so at the moment of the alarm the camera may face the other way. Pointing the camera at the PIR zone on an alarm is the obvious next feature.

```bash
pip install numpy matplotlib pillow
python simulation/alarm_sim.py --check   # tests the 5-second alarm rule
python simulation/alarm_sim.py           # writes docs/media/alarm_simulation.gif
```

## 📡 API

| Endpoint | What it does |
|---|---|
| `GET /api/sensors` | `{"temp":…, "hum":…, "light":…, "rain":0/1, "motion":0/1}` |
| `GET /api/manual?dir=left\|right\|stop` | manual pan (turns auto-pan off) |
| `GET /api/auto_pan?state=1\|0` | auto-pan on or off |
| `GET /api/speed?value=95` | patrol speed (90 = stop) |
| `GET /api/led?blue=1&red=0` | LEDs |
| `GET /api/buzzer?state=0\|1` | buzzer |
| `GET :81/stream` | MJPEG video |

> ⚠️ The API has no login, so anyone on the same network can move the camera or silence the buzzer. Keep it on a private network, or add a token check before using it anywhere shared.

## 🔩 Hardware

| Part | Pin |
|---|---|
| ESP32-S3 camera board (camera pins in the sketch) | – |
| PIR motion sensor | GPIO 4 |
| DHT11 temperature and humidity | GPIO 1 |
| LDR light sensor | GPIO 2 (analog) |
| Rain sensor (LOW = rain) | GPIO 3 |
| Continuous-rotation servo | GPIO 5 |
| Buzzer | GPIO 6 |
| Blue LED (online) / red LED (alarm) | GPIO 7 / GPIO 8 |

## 🚀 Build and run

1. Open [`firmware/Project_code/Project_code.ino`](firmware/Project_code/Project_code.ino) in the Arduino IDE with the ESP32 board package.
2. Install **DHT sensor library** (Adafruit) and **ESP32Servo**.
3. Set your Wi-Fi network at the top of the sketch.
4. Board: your ESP32-S3 camera board, PSRAM enabled. Upload, then open the Serial Monitor at 115200 baud for the IP address.
5. Browse to `http://<device-ip>/`.

## 📁 Repository layout

```
industrial-surveillance/
├── firmware/Project_code/Project_code.ino   ← ESP32-S3 sketch: camera, sensors, alarm, servo, web server
├── simulation/alarm_sim.py                  ← alarm-logic animation and self-check
├── docs/
│   ├── Project_Report.pdf                   ← full project report
│   └── media/                               ← animation
└── index.html                               ← project site (GitHub Pages)
```

## 🔮 Next steps

- Turn the camera toward the PIR zone when the alarm fires
- Add a token to the API
- Push alerts to a phone; record a clip on each alarm
- Solar power and a second camera

## 👨‍💻 Team

**Soham Prabhakar Kadu**, B.Tech CSE (AI & ML), Sanjivani University, Kopargaon. Guide: **Dr. Monika Arya**, Department of CSE (AI & ML), Sanjivani University.
