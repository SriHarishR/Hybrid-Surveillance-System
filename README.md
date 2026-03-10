# Hybrid AI Surveillance System

## Project Overview
This project is an intelligent hybrid surveillance system built for a final-year engineering project. It uses multiple detection engines (YOLOv8, Color Histogram Tracking, Motion Detection) and automatically switches modes based on ambient brightness to identify anomalies such as weapons, fire, or suspicious behavior. When an anomaly is detected, the system records 20 seconds of video, takes a snapshot, and prepares evidence for upload to Supabase cloud storage.

## Features
- **Hybrid Detection**: Seamlessly switches between YOLOv8 object detection, Histogram Tracking, and background subtraction based on scene brightness.
- **Anomaly Detection**: Flags weapons (knife, gun), crowds, fire, or loitering.
- **Event-Driven Recording**: Only records when anomalies are present to save disk space and reduce upload bandwidth.
- **Cloud Evidence Storage**: Uploads recorded video clips and snapshots to Supabase buckets (`recorded_video`, `alert_snapshots`).
- **Dashboard Interface**: Provides a modern UI to view live feeds, check security alerts, and browse recorded files.

## Directory Structure
- `backend/`: FastApi backend, YOLO detection engine, anomaly logic, recording and uploading modules.
- `frontend/`: HTML, CSS, JavaScript files for the modern web dashboard interface.
- `backend/recordings/`: Local storage for footage and snapshots before cloud upload.

## Prerequisites
- Python 3.11+
- Supabase Account (for cloud storage functionality)
- Optional: DroidCam installed on a mobile device for external camera usage

## Required Libraries
The core dependencies in `requirements.txt` are:
- `fastapi` & `uvicorn` (backend server & networking)
- `opencv-python` (image processing, webcam streaming, tracking)
- `ultralytics` (YOLOv8 framework for object detection)
- `supabase` (cloud database interaction)
- `python-multipart` & `python-dotenv` (form handling and environment variables)

## Setup Instructions
1. **Navigate to the repository footprint**.
2. **Install Python dependencies**:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```
3. **Configure Environment Variables**:
   Create a `.env` file in the `backend/` directory with your cloud keys and optional IP camera address:
   ```env
   SUPABASE_URL=your_supabase_project_url
   SUPABASE_KEY=your_supabase_anon_or_service_key
   DROIDCAM_URL="http://192.168.0.x:4747/video"  # Optional: For DroidCam priority
   ```
4. **Create Supabase Buckets**:
   In your Supabase Storage dashboard, create two public buckets:
   - `recorded_video`
   - `alert_snapshots`

## Running the Application
1. **Start the FastAPI Edge Server**:
   ```bash
   cd backend
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```
2. **Access the Dashboard**:
   Open a browser and navigate to: http://localhost:8000/
   - **Username**: `root`
   - **Password**: `Admin@123`

## Testing Tips
- Show an object recognizable by YOLO (like a person) for basic testing. Note that since YOLO nano is used, `knife` or `gun` might require specific prop exposure or using a fine-tuned model for those classes depending on the dataset.
- Block the camera heavily to simulate a dark environment; the system will switch to `Motion Detection` automatically.
"# Hybrid-Surveillance-System" 
