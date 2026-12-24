import os
import httpx


class InvestigationAgent:
    def investigate(self, transaction, prediction, explanation, patterns, documents=None):
        evidence = {
            "transaction": transaction,
            "prediction": prediction,
            "explanation": explanation,
            "patterns": patterns,
        }
        provider = os.getenv("LLM_PROVIDER", "rule_based").lower()
        if provider not in {"", "rule_based", "none"}:
            try:
                return self._provider_response(evidence)
            except Exception:
                pass
        return self._rule_based(evidence)

    def _rule_based(self, evidence):
        transaction = evidence["transaction"]
        prediction = evidence["prediction"]
        probability = float(prediction.get("probability", 0))
        risk = prediction.get("risk_category", "Low Risk")
        amount = transaction.get("amount", 0)
        sender = transaction.get("sender_account", "unknown sender")
        receiver = transaction.get("receiver_account", "unknown receiver")
        return {
            "summary": f"Transaction {transaction.get('transaction_id')} was assigned {risk.lower()} risk by the ML model.",
            "why_flagged": f"The model estimated a fraud risk probability of {probability:.2%} for an amount of {amount:.2f}.",
            "relationships": f"The observed relationship is {sender} to {receiver}. This is a model-generated risk signal, not proof of fraudulent activity.",
            "priority": "Critical" if probability >= 0.90 else "High" if probability >= 0.70 else "Routine",
            "suggested_checks": [
                "Compare the amount with the account's verified historical baseline.",
                "Review frequency and velocity indicators for rapid successive activity.",
                "Validate device, merchant, and location consistency.",
                "Escalate only after verified supporting evidence is reviewed.",
            ],
            "provider": "rule_based",
            "evidence": evidence,
        }

    def _provider_response(self, evidence):
        api_key = os.getenv("LLM_API_KEY")
        base_url = os.getenv("LLM_API_BASE")
        model = os.getenv("LLM_MODEL")
        if not api_key or not base_url or not model:
            raise RuntimeError("LLM configuration incomplete")
        prompt = (
            "Investigate this transaction using only the provided evidence. "
            "Do not invent facts or accuse a person. "
            f"Evidence: {evidence}"
        )
        response = httpx.post(
            f"{base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2},
            timeout=20,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return {"summary": content, "provider": "configured_api", "evidence": evidence}
