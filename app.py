import os, time, yaml, joblib, pandas as pd
from datetime import datetime, timezone
from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy import create_engine
from feast import FeatureStore, RepoConfig
from feast.data_source import PushMode

app = FastAPI(title="UPI Fraud Feature Store")
with open("feature_repo/feature_store.yaml", "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f)
cfg["registry"] = "feature_repo/data/registry.db"
if os.getenv("REDIS_CONN"):
    cfg["online_store"]["connection_string"] = os.getenv("REDIS_CONN")
if os.getenv("POSTGRES_HOST"):
    cfg["offline_store"]["host"] = os.getenv("POSTGRES_HOST")

store = FeatureStore(config=RepoConfig(**cfg))
model = joblib.load("model.joblib")
pg_engine = create_engine(f"postgresql://feast:feastpassword@{os.getenv('POSTGRES_HOST', 'localhost')}:5432/feature_store")

class FraudEvent(BaseModel):
    user_id: int
    avg_spend_30d: float
    tx_count_1h: int
    failed_attempts_1h: int

@app.post("/ingest")
def ingest(ev: FraudEvent):
    t0 = time.perf_counter()
    df = pd.DataFrame([{"user_id": ev.user_id, "event_timestamp": datetime.now(timezone.utc),
                        "avg_spend_30d": ev.avg_spend_30d, "tx_count_1h": ev.tx_count_1h,
                        "failed_attempts_1h": ev.failed_attempts_1h}])
    store.push(push_source_name="fraud_push_source", df=df, to=PushMode.ONLINE)
    df.to_sql("user_fraud_features", pg_engine, if_exists="append", index=False)
    return {"status": "ingested", "ms": round((time.perf_counter() - t0) * 1000, 2)}

@app.get("/predict/{user_id}")
def predict(user_id: int):
    t0 = time.perf_counter()
    feats = store.get_online_features(
        features=["user_fraud_stats:avg_spend_30d", "user_fraud_stats:tx_count_1h", "user_fraud_stats:failed_attempts_1h"],
        entity_rows=[{"user_id": user_id}],
    ).to_dict()
    df = pd.DataFrame({k: feats[k] for k in ["avg_spend_30d", "tx_count_1h", "failed_attempts_1h"]})
    pred = int(model.predict(df)[0]) if df["avg_spend_30d"].notnull().all() else 0
    return {"user_id": user_id, "features": {k: feats[k][0] for k in df.columns},
            "is_fraud": pred, "latency_ms": round((time.perf_counter() - t0) * 1000, 2)}