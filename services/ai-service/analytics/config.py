"""
Centralized configuration for Analytics Service.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# === Paths ===
BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = BASE_DIR / "models"
CHECKPOINTS_DIR = MODELS_DIR / "checkpoints"

# Load .env files — root .env for MONGODB config only
_root_env = BASE_DIR.parent.parent / ".env"
if _root_env.exists():
    load_dotenv(_root_env)  # load first (lower priority)
load_dotenv(override=True)  # local .env overrides

# Create directories
for d in [CHECKPOINTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# === MongoDB ===
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "ecommerce_ai")

# === App === (hardcode analytics service port)
APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = 8002  # Analytics service always on 8002
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# === Model Hyperparameters ===
MODEL_CONFIG = {
    "embed_dim": 64,
    "num_heads": 4,
    "num_layers": 2,
    "max_seq_len": 50,
    "dropout": 0.1,
    "learning_rate": 1e-3,
    "batch_size": 64,
    "epochs": 30,
    "patience": 5,
}
