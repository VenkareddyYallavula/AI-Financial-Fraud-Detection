def robustness_summary(original_accuracy, perturbed_accuracy):
    return {
        "original_accuracy": float(original_accuracy),
        "perturbed_accuracy": float(perturbed_accuracy),
        "accuracy_drop": float(original_accuracy - perturbed_accuracy),
        "method": "Controlled bounded feature perturbation",
        "art_available": False,
        "limitation": "IBM ART was not assumed installed. This module provides a safe proxy until ART is installed and validated.",
    }
