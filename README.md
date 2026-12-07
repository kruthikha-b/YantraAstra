# YANTRAASTRA
### A Time-Aware Adaptive Predictive Maintenance System
**Predict. Explain. Act in Time.**

YantraAstra is a machine learning-powered predictive maintenance platform that anticipates industrial equipment failures using historical machine sensor data. It helps maintenance teams assess machine health, identify potential failures, understand risk factors, and take preventive action before unexpected breakdowns occur.

Unlike conventional maintenance approaches that rely on fixed schedules or reactive repairs, YantraAstra uses predictive analytics to support data-driven maintenance decisions.

## Key Features

- **Failure Prediction:** Estimates machine failure probabilities using trained ML models.
- **Risk Classification:** Categorizes machines into Low, Medium, and High risk levels.
- **Multi-Machine Analysis:** Supports historical data analysis across multiple machines.
- **Ensemble Learning:** Combines Random Forest and XGBoost predictions through weighted model fusion.
- **Explainable AI:** Provides insights into the factors contributing to predicted failures.
- **Failure Type Identification:** Identifies potential failure categories.
- **Maintenance Alerts:** Uses risk levels and lead-time information to support timely maintenance planning.
- **Data Processing:** Implements ETL pipelines to clean, transform, and integrate machine datasets.

## System Architecture

```text
             USER
               |
               v
       REACT FRONTEND
               |
               v
         FLASK REST API
               |
               v
      DATA PREPROCESSING
         & ETL PIPELINE
               |
               v
       MACHINE LEARNING
               |
        +------+------+
        |             |
        v             v
   RANDOM FOREST    XGBOOST
        |             |
        +------+------+
               |
               v
       WEIGHTED FUSION
               |
               v
      FAILURE PROBABILITY
               |
               v
       RISK CLASSIFICATION
               |
               v
     EXPLANATIONS & ALERTS
               |
               v
           DATABASE
```

## Machine Learning Pipeline

1. **Data Ingestion:** Collects historical machine data from multiple industrial datasets.
2. **Preprocessing:** Performs data cleaning, missing-value handling, transformation, and feature preparation.
3. **Model Training:** Trains machine learning models to identify patterns associated with equipment failures.
4. **Prediction:** Generates failure probabilities for machine records.
5. **Model Fusion:** Combines predictions using a weighted ensemble approach.
6. **Risk Assessment:** Classifies machines into Low, Medium, and High risk categories.
7. **Explainability:** Identifies important contributing features for prediction interpretation.
8. **Maintenance Alerts:** Uses risk and lead-time information to support preventive intervention.

## Models Implemented

| Model | Purpose |
|---|---|
| Random Forest | Failure prediction |
| XGBoost | Gradient-boosted failure prediction |
| Weighted Model Fusion | Combines model predictions |

## Datasets

The project uses publicly available industrial predictive maintenance datasets:

- **AI4I 2020 Predictive Maintenance Dataset** — Industrial process and machine sensor data.
- **CNC Milling Dataset** — Machine condition and milling-related data.
- **PRONOSTIA Dataset** — Bearing degradation and condition-monitoring data.

Data preprocessing and integration are performed to prepare the datasets for model development and evaluation.

## Model Evaluation

Evaluation was performed on a test set containing **1,500 samples, including 51 failure cases**.

| Model | F1 Score | PR-AUC |
|---|---:|---:|
| Random Forest | 0.8632 | 0.8835 |
| XGBoost | 0.8462 | 0.8788 |
| Weighted Model Fusion | 0.8600 | 0.8926 |

The evaluation considers both classification performance and precision-recall behavior on an imbalanced dataset.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, Flask |
| Machine Learning | Scikit-learn, XGBoost, LightGBM |
| Data Processing | Pandas, NumPy |
| Explainable AI | SHAP |
| Database | PostgreSQL, SQLAlchemy |
| Migrations | Flask-Migrate, Alembic |
| Deployment | Docker, Gunicorn, Render |

## Project Structure

```text
YantraAstra/
│
├── backend/             # Flask backend and REST APIs
├── frontend/            # React + TypeScript application
├── ml/                  # Machine learning models and pipelines
├── migrations/          # Database migrations
├── tests/               # Automated tests
│
├── Dockerfile           # Production Docker configuration
├── docker-compose.yml   # Container orchestration
├── render.yaml          # Render deployment configuration
├── requirements.txt     # Python dependencies
├── wsgi.py              # Production WSGI entry point
├── Procfile
├── .env.example         # Environment variable template
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/kruthikha-b/YantraAstra.git
cd YantraAstra
```

### 2. Backend Setup

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it:

```bash
# macOS / Linux
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the required environment variables using `.env.example`.

Start the Flask backend using the development entry point configured in the project.

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The Vite development server will display the local frontend URL in the terminal.

### 4. Run Tests

From the project root:

```bash
pytest
```

## Deployment

YantraAstra is configured for containerized deployment using Docker and Render.

The deployment architecture includes:

- Multi-stage Docker builds for the frontend and backend.
- Gunicorn as the production WSGI server.
- PostgreSQL for persistent database storage.
- Render Blueprint configuration for service provisioning.
- Production frontend build served through the backend application.

## Future Scope

- Integration with live IoT sensor streams.
- PLC/SCADA data connectivity.
- Continuous model monitoring and retraining.
- Machine-specific adaptive thresholds.
- Remaining Useful Life (RUL) estimation.
- Maintenance scheduling optimization.

## Author

**Kruthikha Reddy B**

Computer Science and Engineering (Data Science)

[GitHub](https://github.com/kruthikha-b)

---

**YANTRAASTRA — Predict. Explain. Act in Time.**
