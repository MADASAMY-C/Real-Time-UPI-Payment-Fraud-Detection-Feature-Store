Real-Time UPI & Payment Fraud Detection Feature Store

A production-patterned, containerized ML Feature Store built with Feast, FastAPI, PostgreSQL, Redis, and Docker. Designed for sub-10ms real-time payment risk scoring, this project solves the four foundational MLOps engineering problems: offline/online consistency, point-in-time correctness (preventing data leakage), dual-path feature freshness, and low-latency online lookups.


Core Engineering Problems Solved


Engineering Challenge	Solution Implemented
Offline / Online Consistency
	Defined a single user_fraud_stats FeatureView in Feast (feature_repo/features.py) shared across historical model training and live API inference, eliminating training-serving skew.
Point-in-Time Correctness
	Used store.get_historical_features() (ASOF join) against timestamped PostgreSQL records so future attack spikes never leak into past legitimate training rows.
Dual-Path Feature Freshness
	Combined scheduled batch materialization (feast materialize) with real-time event streaming (POST /ingest via Feast PushSource) to update Redis immediately on live bursts.
Low-Latency & Fault Tolerance
	Backed online lookups with an in-memory Redis cache configured with Append-Only File (--appendonly yes) persistence and Docker named volumes to survive container restarts.

Core Engineering Problems SolvedExport to Sheets

Measured Benchmarks & Live Attack Simulation

Tested locally via simulate_fraud.py against the containerized FastAPI + Redis stack:

Scenario	Features Retrieved (avg_spend_30d, tx_count_1h, failed_attempts_1h)	Model Decision	End-to-End Latency
Cold-Cache Baseline Lookup
	(460.0, 1, 0)	is_fraud: 0 (Allow)	40.54 ms
Attack Burst #1 (Warm Redis)
	(480.0, 5, 2)	is_fraud: 0 (Monitor)	7.09 ms
Attack Burst #2 (Velocity Spike)
	(480.0, 10, 4)	is_fraud: 1 (Block)	5.52 ms
Attack Burst #3 (Sustained Attack)
	(480.0, 15, 6)	is_fraud: 1 (Block)	7.45 ms

Measured Benchmarks & Live Attack SimulationExport to Sheets

Project Structure

text
mini-feature-store/
├── .dockerignore               # Excludes venv and cache files from Docker image
├── .gitignore                  # Excludes venv, model.joblib, and local SQLite registry
├── docker-compose.yml          # Orchestrates PostgreSQL, Redis (AOF), and FastAPI
├── Dockerfile                  # Containerizes the FastAPI serving & ingestion API
├── requirements.txt            # Python dependencies (feast, fastapi, scikit-learn, etc.)
├── feature_repo/
│   ├── feature_store.yaml      # Feast offline (Postgres) & online (Redis) configuration
│   └── features.py             # Entity, PostgreSQLSource, PushSource & FeatureView
├── seed_data.py                # Populates historical user behavior & attack spikes
├── train_and_sync.py           # Point-in-time training + Redis materialization
├── app.py                      # FastAPI endpoints (/ingest and /predict/{user_id})
└── simulate_fraud.py           # End-to-end live UPI velocity attack simulator
Use code with caution.
(Note: Build artifacts model.joblib and feature_repo/data/registry.db are excluded via .gitignore and generated automatically during Step 3 below.)

Quickstart Setup Guide


1. Start Infrastructure (PostgreSQL & Redis)

bash
docker compose up -d postgres redis
Use code with caution.

2. Install Python Dependencies

bash
python -m venv venv
# Windows PowerShell: .\venv\Scripts\Activate.ps1
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
Use code with caution.

3. Seed Historical Data, Register Features & Train Model

bash
# Populate PostgreSQL with timestamped historical records
python seed_data.py

# Register Feast FeatureView and PushSource (generates feature_repo/data/registry.db)
cd feature_repo && feast apply && cd ..

# Run point-in-time join, train classifier (generates model.joblib), and sync to Redis
python train_and_sync.py
Use code with caution.

4. Launch the Containerized API & Run Live Simulation

bash
# Build and start the FastAPI service alongside Postgres and Redis
docker compose up -d --build api

# Run the real-time UPI velocity attack simulation
python simulate_fraud.py
Use code with caution.

API Reference

• Interactive Swagger UI: http://localhost:8000/docs
• POST /ingest: Pushes live transaction velocity features to Redis (PushMode.ONLINE) while appending historical rows to PostgreSQL.json
{
  "user_id": 101,
  "avg_spend_30d": 480.0,
  "tx_count_1h": 10,
  "failed_attempts_1h": 4
}
Use code with caution.
• GET /predict/{user_id}: Fetches fresh feature vectors from Redis in < 10 ms and returns the real-time fraud risk prediction (is_fraud: 0 | 1).