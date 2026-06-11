"""
Script train toàn bộ AI từ đầu:
  Step 1: Train BPE Tokenizer
  Step 2: Train Encoder (Embedding Model)

Chạy từ thư mục services/product-service/:
    python -m ai.training.train_encoder

Hoặc:
    python services/product-service/ai/training/train_encoder.py
"""
import sys
import os
import random
import math
import time
from pathlib import Path

# Add product-service to path
SERVICE_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(SERVICE_DIR))

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, random_split

from ai.models.config import (
    ENCODER_CONFIG, ENCODER_TRAINING, TOKENIZER_CONFIG,
    ENCODER_CKPT, TOKENIZER_VOCAB, CHECKPOINTS_DIR, VOCAB_DIR,
)
from ai.models.tokenizer import BPETokenizer
from ai.models.encoder import build_encoder
from ai.training.losses import BidirectionalMNRLoss
from ai.training.dataset import (
    load_all_documents, build_corpus, build_encoder_pairs,
    EncoderPairDataset, collate_encoder_pairs,
    save_dataset, load_dataset, DATA_DIR,
)


# ── Device ────────────────────────────────────────────────────────────────────
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print(f"[Train] Using device: {DEVICE.upper()}")


# ── Step 1: Train Tokenizer ───────────────────────────────────────────────────

def train_tokenizer(force_retrain: bool = False) -> BPETokenizer:
    vocab_path = str(TOKENIZER_VOCAB)

    if Path(vocab_path).exists() and not force_retrain:
        print(f"\n[Tokenizer] Đã có vocab tại {vocab_path}, bỏ qua train.")
        tok = BPETokenizer.load(vocab_path)
        return tok

    print("\n" + "="*60)
    print("STEP 1: Train BPE Tokenizer")
    print("="*60)

    # Corpus từ KB documents
    corpus_path = DATA_DIR / "tokenizer_corpus.json"
    if corpus_path.exists():
        import json
        corpus = json.load(open(corpus_path, encoding="utf-8"))
        print(f"[Tokenizer] Loaded corpus: {len(corpus)} documents")
    else:
        print("[Tokenizer] Building corpus from KB...")
        all_docs = load_all_documents()
        corpus = build_corpus(all_docs)
        save_dataset(corpus, "tokenizer_corpus")

    # Train
    tok = BPETokenizer(vocab_size=TOKENIZER_CONFIG["vocab_size"])
    start = time.time()
    tok.train(corpus, verbose=True)
    elapsed = time.time() - start

    # Save
    VOCAB_DIR.mkdir(parents=True, exist_ok=True)
    tok.save(vocab_path)
    print(f"[Tokenizer] Done in {elapsed:.1f}s. Vocab size: {len(tok)}")
    return tok


# ── Step 2: Build Encoder Training Data ───────────────────────────────────────

def prepare_encoder_data() -> list:
    pairs_path = DATA_DIR / "encoder_pairs.json"
    if pairs_path.exists():
        import json
        pairs = json.load(open(pairs_path, encoding="utf-8"))
        print(f"[Encoder Data] Loaded {len(pairs)} pairs from {pairs_path}")
        return pairs

    print("[Encoder Data] Building training pairs...")
    all_docs = load_all_documents()
    pairs = build_encoder_pairs(all_docs, pairs_per_section=5)
    save_dataset(pairs, "encoder_pairs")
    return pairs


# ── Step 3: Train Encoder ─────────────────────────────────────────────────────

def cosine_schedule_with_warmup(optimizer, warmup_steps, total_steps, min_lr: float = 1e-6):
    """LR schedule: linear warmup → cosine decay."""
    def lr_lambda(step):
        if step < warmup_steps:
            return max(min_lr, step / max(1, warmup_steps))
        progress = (step - warmup_steps) / max(1, total_steps - warmup_steps)
        return max(min_lr, 0.5 * (1 + math.cos(math.pi * progress)))
    return torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)


def train_encoder(tokenizer: BPETokenizer, force_retrain: bool = False):
    print("\n" + "="*60)
    print("STEP 2: Train Encoder (Embedding Model)")
    print("="*60)

    if ENCODER_CKPT.exists() and not force_retrain:
        print(f"[Encoder] Checkpoint đã tồn tại: {ENCODER_CKPT}")
        print("[Encoder] Dùng --force để train lại.")
        return

    # Prepare data
    pairs = prepare_encoder_data()
    if not pairs:
        print("[Encoder] ❌ Không có training data!")
        return

    cfg = ENCODER_TRAINING
    max_length = 128

    # Dataset & split
    dataset = EncoderPairDataset(pairs, tokenizer, max_length=max_length)
    val_size = max(1, int(len(dataset) * cfg["val_split"]))
    train_size = len(dataset) - val_size
    train_ds, val_ds = random_split(dataset, [train_size, val_size])

    train_loader = DataLoader(
        train_ds, batch_size=cfg["batch_size"], shuffle=True,
        collate_fn=collate_encoder_pairs, num_workers=0, drop_last=True,
    )
    val_loader = DataLoader(
        val_ds, batch_size=cfg["batch_size"], shuffle=False,
        collate_fn=collate_encoder_pairs, num_workers=0,
    )

    print(f"[Encoder] Train: {len(train_ds)} pairs | Val: {len(val_ds)} pairs")
    print(f"[Encoder] Batch size: {cfg['batch_size']} | Steps/epoch: {len(train_loader)}")

    # Build model
    # Cập nhật vocab_size từ tokenizer thực tế
    encoder_cfg = dict(ENCODER_CONFIG)
    encoder_cfg["vocab_size"] = len(tokenizer)
    model = build_encoder(encoder_cfg).to(DEVICE)

    # Loss, Optimizer, Scheduler
    loss_fn = BidirectionalMNRLoss(temperature=cfg["temperature"])
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=cfg["learning_rate"],
        weight_decay=cfg["weight_decay"],
        betas=(0.9, 0.999),
    )
    total_steps = cfg["epochs"] * len(train_loader)
    scheduler = cosine_schedule_with_warmup(optimizer, cfg["warmup_steps"], total_steps)

    # ── Training loop ──────────────────────────────────────────────────────────
    best_val_loss = float("inf")
    history = {"train_loss": [], "val_loss": []}

    print(f"\n[Encoder] Starting training for {cfg['epochs']} epochs...")

    for epoch in range(1, cfg["epochs"] + 1):
        # ─ Train ─
        model.train()
        train_loss_sum = 0.0
        t0 = time.time()

        for step, batch in enumerate(train_loader):
            query_ids     = batch["query_ids"].to(DEVICE)
            positive_ids  = batch["positive_ids"].to(DEVICE)
            query_mask    = batch["query_mask"].to(DEVICE)
            positive_mask = batch["positive_mask"].to(DEVICE)

            # Forward
            q_emb = model(query_ids, query_mask)        # (B, D) — L2 normalized
            p_emb = model(positive_ids, positive_mask)  # (B, D)

            loss = loss_fn(q_emb, p_emb)

            # Backward
            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()

            train_loss_sum += loss.item()

            if step % 20 == 0:
                lr = scheduler.get_last_lr()[0]
                print(f"  Epoch {epoch}/{cfg['epochs']} | Step {step}/{len(train_loader)} "
                      f"| loss={loss.item():.4f} | lr={lr:.2e}", end="\r")

        avg_train_loss = train_loss_sum / len(train_loader)

        # ─ Validation ─
        model.eval()
        val_loss_sum = 0.0
        with torch.no_grad():
            for batch in val_loader:
                query_ids     = batch["query_ids"].to(DEVICE)
                positive_ids  = batch["positive_ids"].to(DEVICE)
                query_mask    = batch["query_mask"].to(DEVICE)
                positive_mask = batch["positive_mask"].to(DEVICE)

                q_emb = model(query_ids, query_mask)
                p_emb = model(positive_ids, positive_mask)
                val_loss_sum += loss_fn(q_emb, p_emb).item()

        avg_val_loss = val_loss_sum / max(1, len(val_loader))
        elapsed = time.time() - t0

        history["train_loss"].append(avg_train_loss)
        history["val_loss"].append(avg_val_loss)

        print(f"\n  Epoch {epoch:3d}/{cfg['epochs']} | "
              f"train={avg_train_loss:.4f} | val={avg_val_loss:.4f} | {elapsed:.1f}s")

        # Save checkpoint
        is_best = avg_val_loss < best_val_loss
        if is_best:
            best_val_loss = avg_val_loss
            torch.save({
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "best_val_loss": best_val_loss,
                "config": encoder_cfg,
            }, str(ENCODER_CKPT))
            print(f"  ✅ Best model saved! val_loss={best_val_loss:.4f}")

        if epoch % cfg["save_every"] == 0:
            epoch_path = CHECKPOINTS_DIR / f"encoder_epoch{epoch}.pt"
            torch.save({"epoch": epoch, "model_state_dict": model.state_dict(), "config": encoder_cfg}, str(epoch_path))

    print(f"\n[Encoder] Training complete! Best val_loss={best_val_loss:.4f}")
    print(f"[Encoder] Checkpoint saved → {ENCODER_CKPT}")

    # Save training history
    import json
    with open(CHECKPOINTS_DIR / "encoder_history.json", "w") as f:
        json.dump(history, f, indent=2)


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Train AI Tokenizer + Encoder")
    parser.add_argument("--force", action="store_true", help="Retrain nếu checkpoint đã tồn tại")
    parser.add_argument("--tokenizer-only", action="store_true", help="Chỉ train tokenizer")
    args = parser.parse_args()

    random.seed(42)
    torch.manual_seed(42)

    # Step 1: Tokenizer
    tokenizer = train_tokenizer(force_retrain=args.force)

    if not args.tokenizer_only:
        # Step 2: Encoder
        train_encoder(tokenizer, force_retrain=args.force)

    print("\n🎉 Xong! Bước tiếp theo:")
    print("   python -m ai.training.train_generator")
