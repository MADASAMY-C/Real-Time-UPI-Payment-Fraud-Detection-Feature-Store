from datetime import timedelta
from feast import Entity, FeatureView, Field, PushSource, ValueType
from feast.infra.offline_stores.contrib.postgres_offline_store.postgres_source import PostgreSQLSource
from feast.types import Float32, Int64

user = Entity(name="user", join_keys=["user_id"], value_type=ValueType.INT64)

fraud_batch_source = PostgreSQLSource(
    name="fraud_batch_source",
    table="user_fraud_features",
    timestamp_field="event_timestamp",
)

fraud_push_source = PushSource(
    name="fraud_push_source",
    batch_source=fraud_batch_source,
)

fraud_fv = FeatureView(
    name="user_fraud_stats",
    entities=[user],
    ttl=timedelta(days=30),
    schema=[
        Field(name="avg_spend_30d", dtype=Float32),
        Field(name="tx_count_1h", dtype=Int64),
        Field(name="failed_attempts_1h", dtype=Int64),
    ],
    online=True,
    source=fraud_push_source,
)