import pandas as pd
import joblib
from datetime import datetime, timedelta, timezone
from feast import FeatureStore
from sklearn.tree import DecisionTreeClassifier

store = FeatureStore(repo_path="feature_repo")
now = datetime.now(timezone.utc)

# Automatically pull exact feature names from 'user_fraud_stats'
fv = store.get_feature_view("user_fraud_stats")
feature_cols = [f.name for f in fv.features]
feature_refs = [f"user_fraud_stats:{col}" for col in feature_cols]
print("Detected features:", feature_refs)

# 1. Ground-truth labeled transactions for point-in-time training
entity_df = pd.DataFrame({
    "user_id": list((101, 101, 102)),
    "event_timestamp": [
        now - timedelta(days=3),      # Before attack spike -> legitimate
        now - timedelta(minutes=10),  # After attack spike -> fraud
        now - timedelta(days=1),      # Normal user -> legitimate
    ],
    "is_fraud": list((0, 1, 0)),
})

# 2. Point-in-time join from PostgreSQL
training_df = store.get_historical_features(
    entity_df=entity_df,
    features=feature_refs,
).to_df()

print("\n--- Point-in-Time Fraud Training Data ---")
print(training_df)

# 3. Train & save the fraud classifier
X = training_df[feature_cols].fillna(0)
y = training_df["is_fraud"]

model = DecisionTreeClassifier(max_depth=3, random_state=42).fit(X, y)
joblib.dump(model, "model.joblib")
print("\n[OK] Fraud model trained and saved to model.joblib")

# 4. Materialize (sync) latest baseline features from PostgreSQL -> Redis
store.materialize(
    start_date=now - timedelta(days=10),
    end_date=now + timedelta(minutes=5),
)
print("[OK] Latest fraud features synced to Redis!")