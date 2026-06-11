"""
Script train Generator (GPT-style LM) từ đầu:
  Phase 1: Language Modeling trên toàn bộ KB corpus
  Phase 2: Fine-tune trên (prompt, answer) QA pairs

Chạy từ services/product-service/:
    python -m ai.training.train_generator

Hoặc tiếp tục từ checkpoint:
    python -m ai.training.train_generator --resume
"""
import sys
import os
import json
import math
import time
import random
from pathlib import Path

SERVICE_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(SERVICE_DIR))

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, random_split

from ai.models.config import (
    GENERATOR_CONFIG, GENERATOR_TRAINING,
    GENERATOR_CKPT, CHECKPOINTS_DIR,
)
from ai.models.tokenizer import BPETokenizer, get_tokenizer
from ai.models.generator import build_generator
from ai.training.dataset import (
    load_all_documents, build_lm_corpus, build_generator_data,
    LMDataset, GeneratorDataset, collate_lm,
    save_dataset, load_dataset, DATA_DIR,
)


DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print(f"[Train Generator] Device: {DEVICE.upper()}")


# ── Helpers ───────────────────────────────────────────────────────────────────

def cosine_lr(optimizer, warmup_steps, total_steps):
    def fn(step):
        if step < warmup_steps:
            return step / max(1, warmup_steps)
        p = (step - warmup_steps) / max(1, total_steps - warmup_steps)
        return max(1e-6, 0.5 * (1 + math.cos(math.pi * p)))
    return torch.optim.lr_scheduler.LambdaLR(optimizer, fn)


def evaluate_lm(model, loader, pad_id) -> float:
    model.eval()
    total_loss, total_steps = 0.0, 0
    with torch.no_grad():
        for batch in loader:
            input_ids = batch["input_ids"].to(DEVICE)
            labels = batch["labels"].to(DEVICE)
            attn_mask = batch.get("attention_mask")
            if attn_mask is not None:
                attn_mask = attn_mask.to(DEVICE)
            out = model(input_ids, attention_mask=attn_mask, labels=labels)
            if "loss" in out and not torch.isnan(out["loss"]):
                total_loss += out["loss"].item()
                total_steps += 1
    return total_loss / max(1, total_steps)


# ── Phase 1: Language Modeling ─────────────────────────────────────────────────

def phase1_language_modeling(model, tokenizer, force: bool = False):
    """Train generator trên plain text corpus (LM task)."""
    ckpt_path = CHECKPOINTS_DIR / "generator_phase1.pt"

    if ckpt_path.exists() and not force:
        print(f"\n[Phase1] Checkpoint tồn tại: {ckpt_path}. Bỏ qua.")
        ckpt = torch.load(str(ckpt_path), map_location=DEVICE)
        model.load_state_dict(ckpt["model_state_dict"])
        return model

    print("\n" + "="*60)
    print("PHASE 1: Language Modeling (learn Vietnamese + domain language)")
    print("="*60)

    # Load or build LM corpus
    corpus_path = DATA_DIR / "lm_corpus.json"
    if corpus_path.exists():
        texts = json.load(open(corpus_path, encoding="utf-8"))
        print(f"[Phase1] Loaded {len(texts)} text chunks")
    else:
        print("[Phase1] Building LM corpus...")
        all_docs = load_all_documents()
        texts = build_lm_corpus(all_docs)
        save_dataset(texts, "lm_corpus")

    cfg = GENERATOR_TRAINING
    dataset = LMDataset(texts, tokenizer, max_length=256)
    val_size = max(1, int(len(dataset) * cfg["val_split"]))
    train_size = len(dataset) - val_size
    train_ds, val_ds = random_split(dataset, [train_size, val_size])

    train_loader = DataLoader(train_ds, batch_size=cfg["batch_size"], shuffle=True,
                              collate_fn=collate_lm, num_workers=0, drop_last=True)
    val_loader   = DataLoader(val_ds,   batch_size=cfg["batch_size"], shuffle=False,
                              collate_fn=collate_lm, num_workers=0)

    print(f"[Phase1] Train: {len(train_ds)} | Val: {len(val_ds)} | Steps/epoch: {len(train_loader)}")

    optimizer = torch.optim.AdamW(
        model.parameters(), lr=cfg["learning_rate"],
        weight_decay=cfg["weight_decay"], betas=(0.9, 0.99),
    )
    total_steps = cfg["epochs_lm"] * len(train_loader)
    scheduler = cosine_lr(optimizer, cfg["warmup_steps"], total_steps)

    best_loss = float("inf")
    history = []

    for epoch in range(1, cfg["epochs_lm"] + 1):
        model.train()
        total_loss, n_steps = 0.0, 0
        t0 = time.time()

        for step, batch in enumerate(train_loader):
            input_ids  = batch["input_ids"].to(DEVICE)
            labels     = batch["labels"].to(DEVICE)
            attn_mask  = batch.get("attention_mask")
            if attn_mask is not None:
                attn_mask = attn_mask.to(DEVICE)

            out = model(input_ids, attention_mask=attn_mask, labels=labels)
            loss = out["loss"]

            if torch.isnan(loss):
                print(f"\n  ⚠️  NaN loss at step {step}, skipping")
                continue

            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), cfg["grad_clip"])
            optimizer.step()
            scheduler.step()

            total_loss += loss.item()
            n_steps += 1

            if step % 20 == 0:
                print(f"  P1 Epoch {epoch}/{cfg['epochs_lm']} | step {step}/{len(train_loader)} "
                      f"| loss={loss.item():.4f}", end="\r")

        avg_train = total_loss / max(1, n_steps)
        avg_val   = evaluate_lm(model, val_loader, tokenizer.SPECIAL_IDS["[PAD]"])
        elapsed   = time.time() - t0

        history.append({"epoch": epoch, "train": avg_train, "val": avg_val})
        print(f"\n  P1 Epoch {epoch:3d} | train={avg_train:.4f} | val={avg_val:.4f} | {elapsed:.1f}s")

        if avg_val < best_loss:
            best_loss = avg_val
            torch.save({
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "best_val_loss": best_loss,
                "config": GENERATOR_CONFIG,
                "phase": "lm",
            }, str(ckpt_path))
            print(f"  ✅ Phase1 best saved! val={best_loss:.4f}")

    print(f"\n[Phase1] Done. Best val_loss={best_loss:.4f}")
    return model


# ── Phase 2: QA Fine-tuning ───────────────────────────────────────────────────

def phase2_qa_finetuning(model, tokenizer, force: bool = False):
    """Fine-tune generator trên (prompt, answer) QA pairs."""
    ckpt_path = GENERATOR_CKPT  # Final checkpoint

    if ckpt_path.exists() and not force:
        print(f"\n[Phase2] Final checkpoint tồn tại: {ckpt_path}. Bỏ qua.")
        return model

    print("\n" + "="*60)
    print("PHASE 2: QA Fine-tuning (learn to answer product questions)")
    print("="*60)

    # Load QA pairs
    qa_path = DATA_DIR / "qa_pairs.json"
    if qa_path.exists():
        pairs = json.load(open(qa_path, encoding="utf-8"))
        print(f"[Phase2] Loaded {len(pairs)} QA pairs")
    else:
        print("[Phase2] Building QA pairs...")
        all_docs = load_all_documents()
        pairs = build_generator_data(all_docs)
        save_dataset(pairs, "qa_pairs")

    cfg = GENERATOR_TRAINING
    dataset = GeneratorDataset(pairs, tokenizer, max_length=512)
    val_size = max(1, int(len(dataset) * cfg["val_split"]))
    train_ds, val_ds = random_split(dataset, [len(dataset) - val_size, val_size])

    train_loader = DataLoader(train_ds, batch_size=cfg["batch_size"], shuffle=True,
                              collate_fn=collate_lm, num_workers=0, drop_last=True)
    val_loader   = DataLoader(val_ds,   batch_size=cfg["batch_size"], shuffle=False,
                              collate_fn=collate_lm, num_workers=0)

    print(f"[Phase2] Train: {len(train_ds)} | Val: {len(val_ds)}")

    # Lower LR for fine-tuning
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=cfg["learning_rate"] * 0.3,
        weight_decay=cfg["weight_decay"],
    )
    total_steps = cfg["epochs_qa"] * len(train_loader)
    scheduler = cosine_lr(optimizer, cfg["warmup_steps"] // 2, total_steps)

    best_loss = float("inf")
    history = []

    for epoch in range(1, cfg["epochs_qa"] + 1):
        model.train()
        total_loss, n_steps = 0.0, 0
        t0 = time.time()

        for step, batch in enumerate(train_loader):
            input_ids = batch["input_ids"].to(DEVICE)
            labels    = batch["labels"].to(DEVICE)
            attn_mask = batch.get("attention_mask")
            if attn_mask is not None:
                attn_mask = attn_mask.to(DEVICE)

            out = model(input_ids, attention_mask=attn_mask, labels=labels)
            loss = out["loss"]

            if torch.isnan(loss):
                continue

            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), cfg["grad_clip"])
            optimizer.step()
            scheduler.step()

            total_loss += loss.item()
            n_steps += 1

            if step % 20 == 0:
                print(f"  P2 Epoch {epoch}/{cfg['epochs_qa']} | step {step} "
                      f"| loss={loss.item():.4f}", end="\r")

        avg_train = total_loss / max(1, n_steps)
        avg_val   = evaluate_lm(model, val_loader, tokenizer.SPECIAL_IDS["[PAD]"])
        elapsed   = time.time() - t0

        history.append({"epoch": epoch, "train": avg_train, "val": avg_val})
        print(f"\n  P2 Epoch {epoch:3d} | train={avg_train:.4f} | val={avg_val:.4f} | {elapsed:.1f}s")

        if avg_val < best_loss:
            best_loss = avg_val
            torch.save({
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "best_val_loss": best_loss,
                "config": GENERATOR_CONFIG,
                "phase": "qa",
            }, str(ckpt_path))
            print(f"  ✅ Final best saved! val={best_loss:.4f}")

    print(f"\n[Phase2] Done. Best val_loss={best_loss:.4f}")
    print(f"[Phase2] Final model → {ckpt_path}")
    return model


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--force",  action="store_true", help="Train lại dù đã có checkpoint")
    parser.add_argument("--phase1-only", action="store_true", help="Chỉ Phase 1 (LM)")
    parser.add_argument("--phase2-only", action="store_true", help="Chỉ Phase 2 (QA fine-tune)")
    args = parser.parse_args()

    random.seed(42)
    torch.manual_seed(42)

    # Load tokenizer
    from ai.models.config import TOKENIZER_VOCAB
    if not TOKENIZER_VOCAB.exists():
        print("❌ Chưa có tokenizer! Chạy train_encoder.py trước.")
        sys.exit(1)

    tokenizer = BPETokenizer.load(str(TOKENIZER_VOCAB))

    # Build generator với đúng vocab size
    gen_cfg = dict(GENERATOR_CONFIG)
    gen_cfg["vocab_size"] = len(tokenizer)
    model = build_generator(gen_cfg).to(DEVICE)

    print(f"[Generator] Parameters: {model.count_parameters():,}")

    if not args.phase2_only:
        model = phase1_language_modeling(model, tokenizer, force=args.force)

    if not args.phase1_only:
        # Load best phase1 checkpoint trước khi fine-tune
        p1_ckpt = CHECKPOINTS_DIR / "generator_phase1.pt"
        if p1_ckpt.exists() and not args.phase2_only and not args.force:
            ckpt = torch.load(str(p1_ckpt), map_location=DEVICE)
            model.load_state_dict(ckpt["model_state_dict"])
            print(f"[Loaded Phase1 checkpoint for fine-tuning]")

        model = phase2_qa_finetuning(model, tokenizer, force=args.force)

    print("\n🎉 Generator training complete!")
    print("   Bước tiếp theo:")
    print("   python -m ai.vector_store.indexer   # Build vector store")
    print("   python -m ai.inference.rag_pipeline  # Test RAG")
