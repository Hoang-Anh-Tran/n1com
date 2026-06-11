"""
AI Model Configuration
Tất cả hyperparameters cho Encoder và Generator.
Thiết kế để chạy được trên CPU lẫn GPU.
"""

# ── Tokenizer ─────────────────────────────────────────────────────────────────
TOKENIZER_CONFIG = {
    "vocab_size": 8000,          # BPE vocab size — đủ cho domain e-commerce tiếng Việt
    "min_freq": 2,               # Tần suất tối thiểu để thêm vào vocab
    "special_tokens": {
        "pad": "[PAD]",          # id = 0
        "unk": "[UNK]",          # id = 1
        "bos": "[BOS]",          # id = 2  (beginning of sentence)
        "eos": "[EOS]",          # id = 3  (end of sentence)
        "sep": "[SEP]",          # id = 4  (separator)
        "mask": "[MASK]",        # id = 5  (masked token)
        "cls": "[CLS]",          # id = 6  (classification token)
    },
    "max_length": 512,           # Độ dài tối đa một sequence
}

PAD_ID  = 0
UNK_ID  = 1
BOS_ID  = 2
EOS_ID  = 3
SEP_ID  = 4
MASK_ID = 5
CLS_ID  = 6

# ── Encoder (Embedding Model) ─────────────────────────────────────────────────
ENCODER_CONFIG = {
    "vocab_size": TOKENIZER_CONFIG["vocab_size"],
    "max_seq_len": 256,          # Encoder dùng shorter seq (KB passages)
    "hidden_dim": 256,           # Embedding dimension output
    "num_layers": 4,             # Transformer encoder layers
    "num_heads": 8,              # Attention heads (256 / 8 = 32 per head)
    "ffn_dim": 512,              # Feed-forward hidden dim (2× hidden_dim)
    "dropout": 0.1,
    "pad_id": PAD_ID,
    "normalize_output": True,    # L2-normalize embeddings → cosine sim = dot product
}

# ── Generator (GPT-style LM) ──────────────────────────────────────────────────
GENERATOR_CONFIG = {
    "vocab_size": TOKENIZER_CONFIG["vocab_size"],
    "max_seq_len": 1024,         # Generator cần dài hơn (prompt + answer)
    "hidden_dim": 384,           # Larger than encoder
    "num_layers": 6,             # Transformer decoder layers
    "num_heads": 6,              # 384 / 6 = 64 per head
    "ffn_dim": 1536,             # 4× hidden_dim
    "dropout": 0.1,
    "pad_id": PAD_ID,
    "bos_id": BOS_ID,
    "eos_id": EOS_ID,
    # ~30M parameters — train được trên CPU (chậm) hoặc GPU consumer
}

# ── Training ──────────────────────────────────────────────────────────────────
ENCODER_TRAINING = {
    "batch_size": 16,
    "learning_rate": 2e-4,       # Lower for stability
    "weight_decay": 1e-4,
    "epochs": 30,                # Increased for precision
    "warmup_steps": 50,
    "temperature": 0.05,
    "val_split": 0.1,
    "save_every": 5,
}

GENERATOR_TRAINING = {
    "batch_size": 4,
    "learning_rate": 1.5e-4,    # Lower for stability
    "weight_decay": 1e-4,
    "epochs_lm": 3,
    "epochs_qa": 20,             # Dramatically increased for reasoning
    "warmup_steps": 50,
    "grad_clip": 1.0,
    "val_split": 0.1,
    "save_every": 5,
}

# ── Inference ─────────────────────────────────────────────────────────────────
INFERENCE_CONFIG = {
    "max_new_tokens": 512,       # Max tokens generator sẽ sinh
    "temperature": 0.7,          # Sampling temperature
    "top_k": 40,                 # Top-k sampling
    "top_p": 0.9,                # Nucleus sampling
    "repetition_penalty": 1.2,   # Giảm lặp từ
}

# ── Vector Store ──────────────────────────────────────────────────────────────
VECTOR_STORE_CONFIG = {
    "embedding_dim": ENCODER_CONFIG["hidden_dim"],  # 256
    "search_top_k": 5,           # Default number of retrieved chunks
    "similarity_threshold": 0.35, # Minimum similarity score (Boosted for relevance)
    "chunk_size": 400,           # Max chars per chunk
    "chunk_overlap": 80,         # Overlap between chunks
}

# ── RAG Pipeline ──────────────────────────────────────────────────────────────
RAG_CONFIG = {
    "top_k": VECTOR_STORE_CONFIG["search_top_k"],
    "max_context_length": 1500,  # Max chars of context to include in prompt
    "max_history_turns": 5,      # How many conversation turns to include
}

# ── Paths ─────────────────────────────────────────────────────────────────────
import os
from pathlib import Path

# config.py is at: services/product-service/ai/models/config.py
# So:  .parent = ai/models/
#      .parent.parent = ai/
#      .parent.parent.parent = services/product-service/  ← _BASE
_BASE = Path(__file__).parent.parent.parent  # services/product-service/

AI_DIR           = _BASE / "ai"
CHECKPOINTS_DIR  = AI_DIR / "checkpoints"
VOCAB_DIR        = AI_DIR / "vocab"
ENCODER_CKPT     = CHECKPOINTS_DIR / "encoder_best.pt"
GENERATOR_CKPT   = CHECKPOINTS_DIR / "generator_best.pt"
TOKENIZER_VOCAB  = VOCAB_DIR / "tokenizer.json"
KB_DOCS_DIR      = _BASE / "knowledge_base" / "documents"
VECTOR_STORE_DIR = AI_DIR / "vector_store" / "data"

# Create dirs if not exist
for _d in [CHECKPOINTS_DIR, VOCAB_DIR, VECTOR_STORE_DIR]:
    _d.mkdir(parents=True, exist_ok=True)
