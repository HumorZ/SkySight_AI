# Intelligent Analysis and Q&A Assistant for Tree Obstacle Point Cloud Data

[中文版本](./README.md)

A Web-based 3D point cloud analysis tool specifically designed for the detection and intelligent analysis of power line tree obstacles. By integrating Large Language Models (LLM) with point cloud processing algorithms, users can perform deep analysis on 3D data through natural language conversations.

## Key Features

- **3D Point Cloud Visualization**: Support for loading and displaying 3D point cloud data in PLY format (e.g., power lines, trees, ground).
- **Intelligent Q&A Analysis**: Through the AI assistant, users can inquire about point cloud density, tree obstacle risks, power line distances, etc.
- **Automatic Loading & Replacement**: Automatically loads the default scene (`03_danger_tree_obstacle.ply`) on startup and supports user uploads for real-time analysis.
- **Cross-Platform Compatibility**: Optimized interaction experience for PC (chatbox expanded by default) and mobile (guided chat icon).
- **Integrated Analysis Tools**: Backend integrates professional tools for point cloud statistics, defect detection, and distance measurement.

## Quick Start

### 1. Prerequisites
- Python 3.12+
- `pip` installed

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configuration
Configure your API key and model information in `config/config.json` (refer to `config/config.json.example`).

### 4. Start Server
```bash
# Start in foreground
python3 server.py

# Start in background (recommended)
nohup python3 server.py > server.log 2>&1 &
```
Access URL: `http://localhost:8080`

## Tech Stack

- **Frontend**: Three.js (3D rendering), OrbitControls, Marked.js
- **Backend**: Flask (Python), LangChain/LangGraph (AI orchestration)
- **Data Format**: PLY (Polygon File Format)

---
*Developer: Yu Zhihao (AI Application Test Engineer)*
