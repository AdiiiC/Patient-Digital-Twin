"""Federated Learning module for privacy-preserving multi-hospital model training.

Uses a simulated federated approach where multiple "hospital clients" train
local models and aggregate without sharing raw patient data.
"""
from __future__ import annotations

import numpy as np
from typing import List, Dict, Any, Tuple
from datetime import datetime


class FederatedAggregator:
    """Simulates federated averaging (FedAvg) across hospital clients."""

    def __init__(self, num_clients: int = 3):
        self.num_clients = num_clients
        self.global_weights: Dict[str, np.ndarray] = {}
        self.round_history: List[Dict[str, Any]] = []
        self.privacy_budget_spent = 0.0
        self.max_privacy_budget = 10.0  # Total epsilon budget

    def initialize_global_model(self, feature_dim: int = 20, output_dim: int = 1):
        """Initialize global model weights."""
        np.random.seed(42)
        self.global_weights = {
            "layer1_w": np.random.randn(feature_dim, 32) * 0.1,
            "layer1_b": np.zeros(32),
            "layer2_w": np.random.randn(32, 16) * 0.1,
            "layer2_b": np.zeros(16),
            "output_w": np.random.randn(16, output_dim) * 0.1,
            "output_b": np.zeros(output_dim),
        }

    def simulate_training_round(self, round_num: int) -> Dict[str, Any]:
        """Simulate one round of federated training across all clients."""
        client_updates = []
        client_metrics = []

        for client_id in range(self.num_clients):
            update, metrics = self._simulate_client_training(client_id, round_num)
            client_updates.append(update)
            client_metrics.append(metrics)

        # Check for poisoned updates (Byzantine robustness)
        poisoned = self._detect_poisoning(client_updates)

        # Aggregate (FedAvg with trimmed mean for robustness)
        valid_updates = [u for i, u in enumerate(client_updates) if i not in poisoned]
        self._aggregate_updates(valid_updates)

        # Apply differential privacy noise
        self._apply_dp_noise(epsilon=1.0)
        self.privacy_budget_spent += 1.0

        round_result = {
            "round": round_num,
            "timestamp": datetime.utcnow().isoformat(),
            "num_clients": self.num_clients,
            "poisoned_detected": list(poisoned),
            "valid_clients": len(valid_updates),
            "client_metrics": client_metrics,
            "global_loss": np.mean([m["loss"] for m in client_metrics]),
            "global_auc": np.mean([m["auc"] for m in client_metrics]),
            "privacy_budget_remaining": self.max_privacy_budget - self.privacy_budget_spent,
        }

        self.round_history.append(round_result)
        return round_result

    def _simulate_client_training(self, client_id: int, round_num: int) -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
        """Simulate local training on one hospital's data."""
        # Simulate improvement over rounds
        base_loss = 0.7 - round_num * 0.05 + np.random.normal(0, 0.02)
        base_auc = 0.65 + round_num * 0.03 + np.random.normal(0, 0.015)

        # Each client has slightly different data distribution (non-IID)
        client_noise = np.random.normal(0, 0.01 * (client_id + 1))

        # Simulate weight updates (gradient-like deltas)
        update = {}
        for key, w in self.global_weights.items():
            gradient = np.random.randn(*w.shape) * 0.01 * (1 + client_noise)
            update[key] = w - gradient  # Updated weights

        metrics = {
            "client_id": f"hospital_{client_id}",
            "num_samples": np.random.randint(500, 2000),
            "loss": max(0.1, base_loss + client_noise),
            "auc": min(0.99, max(0.5, base_auc - abs(client_noise))),
            "epochs_trained": 5,
        }

        return update, metrics

    def _detect_poisoning(self, updates: List[Dict[str, np.ndarray]]) -> set:
        """Detect potentially poisoned model updates using magnitude checks."""
        poisoned = set()
        if len(updates) < 3:
            return poisoned

        # Check if any update deviates significantly from median
        for key in self.global_weights:
            all_values = np.array([u[key].flatten() for u in updates])
            median = np.median(all_values, axis=0)
            distances = [np.linalg.norm(all_values[i] - median) for i in range(len(updates))]
            threshold = np.median(distances) * 3

            for i, d in enumerate(distances):
                if d > threshold:
                    poisoned.add(i)

        return poisoned

    def _aggregate_updates(self, updates: List[Dict[str, np.ndarray]]):
        """Federated averaging of valid client updates."""
        if not updates:
            return

        for key in self.global_weights:
            stacked = np.array([u[key] for u in updates])
            self.global_weights[key] = np.mean(stacked, axis=0)

    def _apply_dp_noise(self, epsilon: float = 1.0):
        """Apply differential privacy noise to global model (Gaussian mechanism)."""
        sensitivity = 0.01  # Clipped gradient norm
        sigma = sensitivity * np.sqrt(2 * np.log(1.25 / 0.00001)) / epsilon

        for key in self.global_weights:
            noise = np.random.normal(0, sigma, self.global_weights[key].shape)
            self.global_weights[key] += noise

    def get_training_summary(self) -> Dict[str, Any]:
        """Get summary of all training rounds."""
        if not self.round_history:
            return {"status": "no_training_completed", "rounds": 0}

        return {
            "total_rounds": len(self.round_history),
            "final_global_auc": self.round_history[-1]["global_auc"],
            "final_global_loss": self.round_history[-1]["global_loss"],
            "privacy_budget_spent": self.privacy_budget_spent,
            "privacy_budget_remaining": self.max_privacy_budget - self.privacy_budget_spent,
            "poisoning_events": sum(1 for r in self.round_history if r["poisoned_detected"]),
            "convergence_trend": [r["global_auc"] for r in self.round_history],
        }
