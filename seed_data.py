import pandas as pd
from datetime import datetime, timedelta, timezone
from sqlalchemy import create_engine

engine = create_engine("postgresql://feast:feastpassword@localhost:5432/feature_store")
now = datetime.now(timezone.utc)

data = [
    {"user_id": 101, "event_timestamp": now - timedelta(days=5), "avg_spend_30d": 450.0, "tx_count_1h": 1, "failed_attempts_1h": 0},
    {"user_id": 101, "event_timestamp": now - timedelta(minutes=15), "avg_spend_30d": 480.0, "tx_count_1h": 12, "failed_attempts_1h": 5},
    {"user_id": 101, "event_timestamp": now - timedelta(minutes=1), "avg_spend_30d": 460.0, "tx_count_1h": 1, "failed_attempts_1h": 0},
    {"user_id": 102, "event_timestamp": now - timedelta(days=2), "avg_spend_30d": 3200.0, "tx_count_1h": 2, "failed_attempts_1h": 0},
]

pd.DataFrame(data).to_sql("user_fraud_features", engine, if_exists="replace", index=False)
print("[OK] Seeded realistic fraud patterns into PostgreSQL!")