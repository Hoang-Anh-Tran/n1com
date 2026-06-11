"""
Predictor — load model_best for inference.
Supports all 3 architectures: RNN, LSTM, BiLSTM.
"""
import json
import torch
from pathlib import Path

from models.behavior_models import BehaviorRNN, BehaviorLSTM, BehaviorBiLSTM

CKPT_DIR = Path(__file__).resolve().parent / "checkpoints"
RESULTS_DIR = Path(__file__).resolve().parent / "results"

MODEL_CLASSES = {
    "RNN": BehaviorRNN,
    "LSTM": BehaviorLSTM,
    "BiLSTM": BehaviorBiLSTM,
}

ACTIONS = ["view", "click", "add_to_cart", "purchase",
           "search", "review", "wishlist", "share"]


class BehaviorPredictor:
    """Singleton predictor using model_best for next-action prediction."""

    _instance = None

    def __init__(self):
        self.model = None
        self.model_name = None
        self.meta = None
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.loaded = False
        self.comparison = None
        self._load()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _load(self):
        ckpt_path = CKPT_DIR / "model_best.pt"
        meta_path = CKPT_DIR / "model_meta.pt"
        results_path = RESULTS_DIR / "comparison_results.json"

        if not ckpt_path.exists() or not meta_path.exists():
            print("[BehaviorPredictor] No model_best found. Run train_compare.py first.")
            return

        # Load metadata
        self.meta = torch.load(meta_path, map_location="cpu")
        self.model_name = self.meta["model_best"]

        # Rebuild model
        Cls = MODEL_CLASSES[self.model_name]
        self.model = Cls(
            num_actions=self.meta["num_actions_emb"],
            num_products=self.meta["num_products"],
            embed_dim=self.meta["embed_dim"],
            hidden_dim=self.meta["hidden_dim"],
            num_layers=self.meta["num_layers"],
            dropout=self.meta["dropout"],
        ).to(self.device)

        ckpt = torch.load(ckpt_path, map_location=self.device)
        self.model.load_state_dict(ckpt["state_dict"])
        self.model.eval()
        self.loaded = True

        print(f"[BehaviorPredictor] {self.model_name} loaded "
              f"(epoch={ckpt.get('epoch','?')}, val_acc={ckpt.get('val_acc','?'):.4f})")

        # Load comparison results
        if results_path.exists():
            with open(results_path, "r") as f:
                self.comparison = json.load(f)

    def predict_next_action(self, action_sequence, product_sequence):
        """
        Predict next action given sequences of action names and product IDs.
        Returns dict with predicted action, probabilities, model info.
        """
        if not self.loaded:
            return {"error": "Model not loaded", "predicted_action": "view"}

        action2idx = self.meta["action2idx"]
        product2idx = self.meta["product2idx"]

        # Convert to indices
        a_ids = [action2idx.get(a, 1) for a in action_sequence[-10:]]
        p_ids = [product2idx.get(p, 0) for p in product_sequence[-10:]]

        # Pad if shorter than 10
        while len(a_ids) < 10:
            a_ids.insert(0, 0)
            p_ids.insert(0, 0)

        a_t = torch.tensor([a_ids], dtype=torch.long, device=self.device)
        p_t = torch.tensor([p_ids], dtype=torch.long, device=self.device)

        with torch.no_grad():
            logits = self.model(a_t, p_t)
            probs = torch.softmax(logits, dim=-1)[0].cpu().numpy()

        pred_idx = int(probs.argmax())
        predicted_action = ACTIONS[pred_idx]

        return {
            "predicted_action": predicted_action,
            "confidence": float(probs[pred_idx]),
            "probabilities": {ACTIONS[i]: round(float(probs[i]), 4) for i in range(len(ACTIONS))},
            "model": self.model_name,
            "model_info": f"{self.model_name} (model_best)",
        }

    def get_comparison_results(self):
        """Return model comparison data for frontend display."""
        if self.comparison:
            return self.comparison
        return {"error": "No comparison results found. Run train_compare.py first."}

    def get_model_status(self):
        """Return status of all 3 models + model_best."""
        models = []
        for name in ["RNN", "LSTM", "BiLSTM"]:
            ckpt = CKPT_DIR / f"{name.lower()}_best.pt"
            info = {
                "name": name,
                "architecture": {"RNN": "Vanilla RNN", "LSTM": "Standard LSTM",
                                 "BiLSTM": "Bidirectional LSTM"}[name],
                "loaded": ckpt.exists(),
                "is_best": name == self.model_name,
            }
            if self.comparison and name in self.comparison.get("models", {}):
                m = self.comparison["models"][name]
                info["accuracy"] = m.get("accuracy", 0)
                info["f1_macro"] = m.get("f1_macro", 0)
                info["f1_weighted"] = m.get("f1_weighted", 0)
                info["params"] = m.get("params", 0)
            models.append(info)
        return {
            "models": models,
            "model_best": self.model_name,
            "active": self.loaded,
        }
