# Imagine Cup Intelligent Monitoring and Model Training System

This project is a **full-stack intelligent monitoring system** that integrates real-time visual analytics with iterative AI model training. It combines a Django/FastAPI backend, a React-based frontend dashboard, and Azure Custom Vision for object detection and continuous model optimisation.

The system is designed to support **closed-loop model improvement**, where increasingly precise and higher-quality data are repeatedly incorporated into the training pipeline to achieve improved performance.

---

## System Overview

- **Backend**: Django / FastAPI  
  Provides APIs for local image access and processes JSON report data containing object bounding boxes.

- **Frontend**: React  
  Visualises video analysis results and displays model training performance metrics.

- **AI Training**: Azure Custom Vision  
  Performs object detection training and iterative model refinement.

---

## Quick Start Guide

### Backend Service

The backend exposes APIs for accessing local images and handling JSON report data containing object coordinates `(x, y, w, h)`.

```bash
cd backend
source ../.venv/bin/activate
python manage.py runserver 127.0.0.1:8000
```

---

### Frontend Dashboard

The frontend dashboard visualises video analysis results and model training metrics.

```bash
cd frontend
npm install
npm run dev
```

Access the dashboard at:

```
http://127.0.0.1:3000
```

---

### Data Synchronisation to Azure (Model Training)

Run the synchronisation script to upload local frame images and bounding box annotations from `media/reports_data` to Azure Custom Vision.

```bash
cd model
python -c "from trainer import sync_data_to_custom_vision; sync_data_to_custom_vision()"
```

---

## Configuration and Customisation

### Azure Credentials

To use your own Azure Custom Vision resources, update the credentials in the following file.

**File:** `model/trainer.py`

Replace the following variables:

- `ENDPOINT`  
  Found on the *Keys and Endpoint* page of your Azure Custom Vision resource.

- `TRAINING_KEY`  
  API key from the same page.

- `PROJECT_ID`  
  A 36-character Project ID from the project *Settings* page on CustomVision.ai.

---

### Performance Metrics API

**File:** `model/dashboard_api.py`

This API runs on port `8001` and retrieves training iteration metrics (`mAP`, `Precision`, `Recall`) for frontend visualisation.

---

## Project Structure

```
.
├── backend
│   ├── media
│   │   ├── detected_frames
│   │   └── reports_data
│   └── manage.py
├── frontend
│   ├── src
│   └── package.json
├── model
│   ├── trainer.py
│   └── dashboard_api.py
└── README.md
```

---

## Key Features

- Full-stack intelligent monitoring architecture  
- Iterative model retraining with progressively refined data  
- Real-time visual analytics dashboard  
- Automated data synchronisation with Azure Custom Vision  
- Performance tracking across training iterations

---

## Intended Use Cases

- Smart surveillance and monitoring systems  
- AI-driven video analytics platforms  
- Closed-loop model optimisation pipelines  
- Imagine Cup and applied AI engineering projects
