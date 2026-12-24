import pytest


pytestmark = pytest.mark.implemented


def test_graph_nodes_and_edges(synthetic_transactions):
    from ai_engine.temporal_graph.graph_builder import build_transaction_graph

    graph = build_transaction_graph(synthetic_transactions)
    assert graph["nodes"]
    assert graph["edges"]
    assert graph["edges"][0]["source"].startswith("A")
    assert graph["edges"][1]["is_fraud"] == 1


def test_missing_timestamps_are_represented():
    from ai_engine.temporal_graph.graph_builder import build_transaction_graph

    graph = build_transaction_graph([{
        "transaction_id": "TX-X",
        "sender_account": "A",
        "receiver_account": "B",
        "amount": 100,
    }])
    assert graph["edges"][0]["timestamp"] == ""
