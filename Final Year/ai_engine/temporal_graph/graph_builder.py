import pandas as pd


def build_transaction_graph(frame: pd.DataFrame):
    if not isinstance(frame, pd.DataFrame):
        frame = pd.DataFrame(frame)
    nodes = {}
    edges = []
    for _, row in frame.iterrows():
        sender = str(row.get("sender_account", "UNKNOWN"))
        receiver = str(row.get("receiver_account", "UNKNOWN"))
        merchant = row.get("merchant_id")
        device = row.get("device_id")
        nodes.setdefault(sender, {"id": sender, "type": "account", "label": sender})
        nodes.setdefault(receiver, {"id": receiver, "type": "account", "label": receiver})
        if pd.notna(merchant):
            nodes.setdefault(str(merchant), {"id": str(merchant), "type": "merchant", "label": str(merchant)})
        if pd.notna(device):
            nodes.setdefault(str(device), {"id": str(device), "type": "device", "label": str(device)})
        edge_target = str(merchant) if pd.notna(merchant) else receiver
        edges.append({
            "source": sender,
            "target": edge_target,
            "transaction_id": str(row.get("transaction_id", "")),
            "timestamp": str(row.get("timestamp", "")),
            "amount": float(row.get("amount", 0) or 0),
            "is_fraud": int(row.get("is_fraud", 0) or 0),
            "type": str(row.get("transaction_type", "unknown")),
        })
    return {"nodes": list(nodes.values()), "edges": edges}
