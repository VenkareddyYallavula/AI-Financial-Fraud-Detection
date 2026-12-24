def shap_style_explanation(features, probability):
    values = []
    for name, value in features.items():
        if name == "amount":
            contribution = float(value) / 10000
        elif name in {"velocity", "frequency", "amount_deviation"}:
            contribution = float(value) * 0.03
        elif name == "account_age":
            contribution = -float(value) / 10000
        else:
            contribution = float(value) * 0.01
        values.append({"feature": name, "value": value, "contribution": round(contribution, 6)})
    values.sort(key=lambda item: abs(item["contribution"]), reverse=True)
    return {
        "method": "proxy_feature_contribution",
        "note": "Not native SHAP output; replace with SHAP TreeExplainer after trained artifacts are loaded.",
        "probability": probability,
        "features": values,
    }


def dice_style_counterfactual(features, target_probability=0.5):
    candidates = []
    amount = float(features.get("amount", 0))
    velocity = float(features.get("velocity", 0))
    candidates.append({"feature": "amount", "current": amount, "hypothetical": round(max(1, amount * 0.5), 2), "target_probability_hint": target_probability})
    candidates.append({"feature": "velocity", "current": velocity, "hypothetical": max(0, round(velocity * 0.5, 2)), "target_probability_hint": target_probability})
    return {
        "method": "eligible_feature_proxy",
        "note": "Hypothetical examples only. No immutable fields are changed.",
        "changes": candidates,
    }
