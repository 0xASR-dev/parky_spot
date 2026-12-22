# ParkySpot: IoT-Based Smart Parking Dashboard

[![Python](https://img.shields.io/badge/python-3.8+-green.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/flask-2.3+-orange.svg)](https://flask.palletsprojects.com)

## Overview

ParkySpot is an IoT parking project I built during my graduation. An ESP32 board reads one sensor in each parking slot and reports to a Flask website over Wi-Fi. The website shows which slots are free and lets people book one by the hour.

![Home page with the live slot list and map](docs/home.png)

### The hardware side

- Four digital sensors on GPIO 5, 19, 18 and 23, one for each slot. LOW means a car is present.
- Firmware in Arduino C++: [`espcode/running.ino/running.ino`](espcode/running.ino/running.ino)
- Every 5 seconds the board sends all four readings in one HTTP POST to `/update-sensor-data`.
- The website explains the wiring, the data flow and the firmware on its `/hardware` page.

![Hardware page with the wiring of the four sensors](docs/hardware.png)

The screenshots use the sample data from `seed_data.py`.

### Key Features

- **Real-time Sensor Monitoring** - An ESP32 detects vehicle presence and reports every 5 seconds
- **Interactive Map** - Leaflet.js-powered map showing parking locations with live availability
- **Slot Booking System** - Reserve parking spots with QR code confirmation
- **WebSocket Updates** - Flask-SocketIO enables real-time dashboard updates
- **Admin Dashboard** - Manage parking areas and spots through web interface

## Technology Stack

| Component | Technology |
|-----------|------------|
| **Backend** | Python, Flask, Flask-SQLAlchemy, Flask-SocketIO |
| **Database** | SQLite (dev) / PostgreSQL (production) |
| **Frontend** | HTML, Tailwind CSS, JavaScript, Leaflet.js |
| **IoT Hardware** | ESP32 with digital-output sensors, such as IR modules |
| **Real-time** | Socket.IO for WebSocket communication |

## Project Structure

```
parky_spot/
├── app/
│   ├── __init__.py          # Flask app initialization
│   ├── config.py             # Configuration (env variables)
│   ├── models.py             # SQLAlchemy database models
│   ├── routes.py             # API endpoints and page routes
│   ├── sockets.py            # WebSocket event handlers
│   ├── static/
│   │   └── Images/           # Static assets
│   └── templates/            # Jinja2 HTML templates
│       ├── home.html         # Main dashboard
│       ├── login.html        # User login
│       ├── signup.html       # User registration
│       ├── slotbooking.html  # Slot booking page
│       ├── hardware.html     # How the ESP32 side works
│       └── ...
├── espcode/
│   └── running.ino/          # ESP32 Arduino code
├── instance/                 # SQLite database (auto-generated)
├── run.py                    # Application entry point
├── requirements.txt          # Python dependencies
├── test_sensor_update.py     # Check for the sensor endpoint
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.8+
- pip (Python package manager)
- ESP32 development board (for IoT functionality)

### 1. Clone & Setup

```bash
git clone https://github.com/0xASR-dev/parky_spot.git
cd parky_spot

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Optional: live updates in the browser (not used on Vercel)
pip install flask-socketio
```

### 2. Configure Environment

Optional for development. To change a setting, create a `.env` file in the project folder:

```
SECRET_KEY=your-secret-key
DATABASE_URL=sqlite:///parkyspot.db
```

### 3. Run the Application

```bash
python run.py
```

The application will be available at `http://localhost:5000`

### 4. Add sample data (optional)

```bash
python seed_data.py        # Deletes existing data, then adds sample users, areas and spots
python add_sensor_data.py  # Adds simulated sensor readings, no board needed
```

## ESP32 Sensor Setup

### Hardware Requirements

- ESP32 development board
- One digital-output sensor per parking spot, LOW when a car is present, such as an IR module (the firmware does not drive ultrasonic sensors)
- WiFi network

### Wiring

| ESP32 Pin | Sensor |
|-----------|--------|
| GPIO 5 | Sensor 1 |
| GPIO 19 | Sensor 2 |
| GPIO 18 | Sensor 3 |
| GPIO 23 | Sensor 4 |

### Firmware Configuration

1. Open `espcode/running.ino/running.ino` in Arduino IDE
2. Update WiFi credentials:
   ```cpp
   const char* ssid = "YOUR_WIFI_SSID";
   const char* password = "YOUR_WIFI_PASSWORD";
   ```
3. Update Flask server IP:
   ```cpp
   const char* serverURL = "http://YOUR_SERVER_IP:5000/update-sensor-data";
   ```
4. Upload to ESP32

### Sensor Data Flow

```
ESP32 Sensors → HTTP POST → Flask /update-sensor-data → Database + SocketIO → Dashboard
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Main dashboard |
| GET | `/login` | Login page |
| POST | `/login` | Authenticate user |
| GET | `/signup` | Registration page |
| POST | `/signup` | Register user |
| GET | `/api/parking-areas` | Get all parking areas |
| GET | `/api/parking-area/<id>` | Get parking area details |
| GET | `/api/parking-spots/<area_id>` | Get spots for area |
| POST | `/update-sensor-data` | Receive sensor data (ESP32) |
| GET | `/hardware` | How the ESP32 side works |
| GET | `/add-parking-area` | Add parking area form |
| GET | `/add-parking-spot` | Add parking spot form |

## Deployment

### Local Development

```bash
python run.py
```

### Production (Gunicorn + Eventlet)

```bash
pip install gunicorn eventlet flask-socketio
gunicorn --worker-class eventlet -w 1 --bind 0.0.0.0:5000 run:app
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Flask secret key | Random |
| `DATABASE_URL` | Database connection string | `sqlite:///parkyspot.db` |
| `FLASK_ENV` | Environment mode | `development` |

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/new-feature`
3. Commit changes: `git commit -m 'Add new feature'`
4. Push to branch: `git push origin feature/new-feature`
5. Open a Pull Request

## License

This project is licensed under the MIT License.

## Contact

- **GitHub Issues**: [https://github.com/0xASR-dev/parky_spot/issues](https://github.com/0xASR-dev/parky_spot/issues)
