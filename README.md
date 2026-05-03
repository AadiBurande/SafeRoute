<div align="center">

# 🗺️ SafeRoute

### Dynamic Safe Tourist Routing on Real Urban Road Networks

*A DAA Case Study — Dijkstra · A\* · Bellman-Ford on Live OSM Data*

<br/>

![Next.js](https://img.shields.io/badge/Next.js-16.2-black?style=for-the-badge&logo=next.js)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688?style=for-the-badge&logo=fastapi)
![Leaflet](https://img.shields.io/badge/Leaflet-1.9-199900?style=for-the-badge&logo=leaflet)
![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)

<br/>

> **SafeRoute** fetches real road networks from OpenStreetMap, models them as weighted directed graphs, and runs three shortest-path algorithms simultaneously to find the safest tourist route — letting you compare algorithm efficiency, path quality, and exploration behaviour in real time.

<br/>

---

</div>

## ✨ Features

- 🗺️ **Live OSM Road Graph** — real Pune road network via OSMnx, no synthetic data
- 🔵 **3 Algorithms Simultaneously** — Dijkstra, A\*, and Bellman-Ford run in parallel on every route request
- ⚖️ **Safety Priority Slider** — α parameter blends distance vs safety weighting in real time
- ⚡ **Algorithm Animation** — replay each algorithm's node exploration order step-by-step on the map
- 🚨 **Dynamic Incidents** — right-click any node to flag it as blocked/dangerous; all algorithms reroute instantly
- 📊 **Metrics Panel** — side-by-side comparison of distance, safety score, nodes explored, execution time
- 🔍 **Per-Segment Breakdown** — inspect every road segment's highway type, distance, and safety bar
- 📄 **PDF + CSV Export** — generate a full comparison report or download raw data

---

## 🖥️ Demo

<div align="center">

| Map View | Metrics Panel | Algorithm Animation |
|:---:|:---:|:---:|
| Interactive node selection, incident overlay, coloured paths per algorithm | KPI grid, comparison table, animated bar charts, Recharts visualisation | Step-by-step exploration replay with speed control |

</div>

---

## 🧠 Algorithms

| Algorithm | Time Complexity | Heuristic | Handles Negative Weights | Best For |
|---|---|---|---|---|
| **Dijkstra** | O((V+E) log V) | ✗ | ✗ | Baseline optimal routing |
| **A\*** | O(E log V) | ✓ Haversine | ✗ | Speed-critical routing |
| **Bellman-Ford** | O(V × E) | ✗ | ✓ | High-incident scenarios |

**Edge weight function:**

```
w(e) = (1 - α) × d(e)  +  α × (1 - s(e)) × d(e)
```

- `d(e)` — haversine distance in metres
- `s(e)` — safety score ∈ [0, 1]
- `α` — user-controlled safety priority (0 = fastest, 1 = safest)

---

## 🏗️ Tech Stack

### Frontend
| Tech | Version | Purpose |
|---|---|---|
| Next.js | 16.2 | React framework |
| Leaflet + react-leaflet | 1.9 | Interactive map |
| Recharts | 3.8 | Algorithm visualisation charts |
| Zustand | 5.0 | Client-side state management |
| jsPDF + autotable | 4.2 / 5.0 | PDF report export |
| Tailwind CSS | v4 | Styling |
| Lucide React | — | Icons |

### Backend
| Tech | Purpose |
|---|---|
| FastAPI | REST API server |
| OSMnx | OpenStreetMap road graph extraction |
| NetworkX | Graph data structure and traversal |
| Uvicorn | ASGI server |

---

## 🚀 Getting Started

### Prerequisites

- Node.js ≥ 18
- Python ≥ 3.10
- Git

---

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/saferoute.git
cd saferoute
```

---

### 2. Start the Backend

```bash
cd backend

# Create a virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn main:app --reload --port 8000
```

Backend will be live at **http://localhost:8000**

API docs available at **http://localhost:8000/docs**

---

### 3. Start the Frontend

```bash
cd frontend

# Install dependencies
npm install

# Run dev server
npm run dev
```

Frontend will be live at **http://localhost:3000**

---

## 📁 Project Structure

```
saferoute/
├── backend/
│   ├── main.py                  # FastAPI app & route handlers
│   ├── graph.py                 # OSMnx graph construction & safety weighting
│   ├── algorithms/
│   │   ├── dijkstra.py          # Dijkstra implementation
│   │   ├── astar.py             # A* with haversine heuristic
│   │   └── bellman_ford.py      # Bellman-Ford implementation
│   ├── models.py                # Pydantic request/response models
│   └── requirements.txt
│
├── frontend/
│   ├── app/
│   │   ├── page.tsx             # Root layout — 3-column shell
│   │   ├── globals.css          # Design system & CSS variables
│   │   └── store/
│   │       └── useRouteStore.ts # Zustand global state
│   ├── components/
│   │   ├── Map.tsx              # Leaflet map with path/animation layers
│   │   ├── ControlPanel.tsx     # Left panel — settings, route, incidents
│   │   └── MetricsPanel.tsx     # Right panel — analysis, export
│   └── package.json
│
└── README.md
```

---

## 🔌 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/cities` | List available cities |
| `GET` | `/api/graph/{city}` | Get nodes, edges, metadata |
| `POST` | `/api/route` | Run all 3 algorithms, return results |
| `POST` | `/api/incidents` | Add incident to a node |
| `DELETE` | `/api/incidents/{node_id}` | Remove specific incident |
| `DELETE` | `/api/incidents` | Clear all incidents |
| `GET` | `/api/regenerate` | Regenerate graph with new seed |

### Route Request

```json
{
  "city":       "kothrud",
  "seed":       42,
  "hour":       14,
  "start":      12345678,
  "end":        87654321,
  "alpha":      0.6,
  "algorithms": ["dijkstra", "astar", "bellman_ford"]
}
```

---

## 📊 Experimental Results

Tested on Kothrud, Pune — 1 km radius, seed 42, hour 14:00, α = 0.5:

| Metric | Dijkstra | A\* | Bellman-Ford |
|---|---|---|---|
| Nodes Explored | ~200 | ~75 | ~350 |
| Execution Time | ~4 ms | ~2 ms | ~22 ms |
| Path Quality | Optimal | Optimal | Optimal |
| Best use case | General | Speed | High incidents |

> All three algorithms find the **same optimal path** under standard conditions. The key differentiator is **efficiency** — A\* explores ~60% fewer nodes than Dijkstra.

---

## 🎓 Academic Context

This project is a **Third Year B.E. Computer Engineering — DAA Case Study** submission.

**Core DAA concepts demonstrated:**
- Graph representation (adjacency list, directed weighted graph)
- Greedy algorithms (Dijkstra, A\*)
- Dynamic programming (Bellman-Ford edge relaxation)
- Heuristic search and admissibility proof
- Time & space complexity analysis
- Real-world algorithm benchmarking

---

## 👤 Author

**Aadi Burande**
Third Year B.E. Computer Engineering
Pune, Maharashtra

---

<div align="center">

*Built for DAA Case Study — Semester II · 2025–26*

</div>
