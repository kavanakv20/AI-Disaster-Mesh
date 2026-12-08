# AI Disaster Mesh Network

An AI-powered disaster-resilient mesh network simulation using **Python, FastAPI, React, Random Forest, Q-Learning, and NetworkX**.

## Overview

AI Disaster Mesh Network is a simulation project that studies network failures during disasters and compares different routing and recovery approaches.

The system simulates a virtual mesh network of 75 nodes and analyzes network connectivity under different disaster scenarios.

## Features

- Virtual mesh network simulation
- Earthquake, flood, congestion, and combined disaster scenarios
- Random Forest-based fault detection
- Q-Learning-based recovery routing
- Dynamic Dijkstra routing
- Emergency relay simulation
- Interactive React dashboard
- Network performance comparison

## Technologies

**Frontend:** React, Vite, JavaScript, CSS

**Backend:** Python, FastAPI

**AI/ML:** Random Forest, Q-Learning, Scikit-learn

**Network Simulation:** NetworkX, NumPy

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/AI-Disaster-Mesh.git
cd AI-Disaster-Mesh
```

### 2. Create a Python virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

For Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install backend dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Start the backend

```bash
cd backend
python -m uvicorn api:app --reload --port 8000
```

Backend API documentation:

http://127.0.0.1:8000/docs

### 5. Start the frontend

Open another terminal in the project root:

```bash
cd frontend
npm install
npm run dev
```

Open:

http://localhost:5173

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API status |
| GET | `/api/health` | Health check |
| POST | `/api/simulate` | Execute disaster simulation |

### Example Simulation Request

```json
{
  "scenario": "earthquake",
  "severity": "medium"
}
```

Supported scenarios: `earthquake`, `flood`, `congestion`, `combined`.

Supported severity levels: `low`, `medium`, `high`.

## Future Improvements

- Real-time sensor integration
- Larger mesh network simulations
- Additional AI routing algorithms
- Cloud deployment
- IoT device integration

## License

No license has been selected yet. Add a license file if you want to permit reuse, modification, and redistribution.
