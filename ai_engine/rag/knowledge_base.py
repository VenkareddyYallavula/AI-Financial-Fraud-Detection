from pathlib import Path


class LightweightKnowledgeBase:
    def __init__(self):
        self.documents = [
            {"title": "Fraud risk definition", "text": "A model probability is a risk signal and not proof of fraud."},
            {"title": "Investigation procedure", "text": "Compare transaction amount, velocity, frequency, location, device, and account history before escalation."},
            {"title": "Explainability", "text": "SHAP contributions describe model inputs. Counterfactuals are hypothetical explanations, not recommendations."},
            {"title": "Risk categories", "text": "Medium risk starts at 0.40, high risk at 0.70, and critical risk at 0.90 by default."},
        ]

    def retrieve(self, query, limit=3):
        words = set(query.lower().split())
        ranked = sorted(self.documents, key=lambda item: len(words.intersection(set(item["text"].lower().split()))), reverse=True)
        return ranked[:limit]
