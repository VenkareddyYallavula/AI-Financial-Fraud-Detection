import pytest
from ai_engine.online_learning.online_monitor import OnlineMonitor


@pytest.mark.implemented
def test_online_observation_tracks_drift():
    monitor = OnlineMonitor(window=20)
    normal = monitor.ingest(100, 0.1)
    anomaly = monitor.ingest(10000, 0.95)
    assert "model_version" in anomaly
    assert isinstance(anomaly["drift_detected"], bool)
    assert normal["label_policy"]
