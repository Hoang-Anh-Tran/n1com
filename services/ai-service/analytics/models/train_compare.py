"""
Train & Compare: RNN vs LSTM vs BiLSTM
=======================================
1. Load data_user500.csv
2. Build sequences for next-action prediction
3. Train all 3 models with identical hyper-parameters
4. Evaluate: Accuracy, F1, Precision, Recall, Confusion Matrix
5. Generate comparison plots  →  frontend/img/plots/
6. Select & save model_best
"""
import csv
import json
import os
import random
import shutil
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.metrics import (
    accuracy_score, f1_score, precision_score, recall_score,
    confusion_matrix, classification_report,
)

from models.behavior_models import BehaviorRNN, BehaviorLSTM, BehaviorBiLSTM

# ──────────────────────────────────────────────
# Config
# ──────────────────────────────────────────────
BASE_DIR   = Path(__file__).resolve().parent.parent          # analytics-service/
CSV_PATH   = BASE_DIR / "data_user500.csv"
CKPT_DIR   = BASE_DIR / "models" / "checkpoints"
PLOT_DIR   = BASE_DIR.parent.parent / "frontend" / "img" / "plots"
RESULTS_DIR = BASE_DIR / "models" / "results"

ACTIONS     = ["view", "click", "add_to_cart", "purchase",
               "search", "review", "wishlist", "share"]
# PAD=0, real actions 1..8
ACTION2IDX  = {a: i + 1 for i, a in enumerate(ACTIONS)}
NUM_ACTIONS_EMB = len(ACTIONS) + 1          # 9 (incl PAD)
NUM_CLASSES     = len(ACTIONS)              # 8

SEQ_LEN     = 10
EMBED_DIM   = 64
HIDDEN_DIM  = 128
NUM_LAYERS  = 2
DROPOUT     = 0.3
BATCH_SIZE  = 64
EPOCHS      = 80
PATIENCE    = 12
LR          = 1e-3

random.seed(42)
np.random.seed(42)
torch.manual_seed(42)


# ──────────────────────────────────────────────
# Dataset
# ──────────────────────────────────────────────
class BehaviorDataset(Dataset):
    def __init__(self, sequences):
        self.data = sequences

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        s = self.data[idx]
        return (torch.tensor(s["action_ids"], dtype=torch.long),
                torch.tensor(s["product_ids"], dtype=torch.long),
                torch.tensor(s["target"], dtype=torch.long))


# ──────────────────────────────────────────────
# Data Loading
# ──────────────────────────────────────────────
def load_and_preprocess(csv_path):
    rows = []
    with open(csv_path, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(r)
    print(f"  Loaded {len(rows)} rows")

    # Product vocab
    products = sorted(set(r["product_id"] for r in rows))
    product2idx = {"<PAD>": 0}
    for i, p in enumerate(products):
        product2idx[p] = i + 1
    num_products = len(product2idx)

    # Group by user
    user_data = defaultdict(list)
    for r in rows:
        user_data[r["user_id"]].append(r)
    for uid in user_data:
        user_data[uid].sort(key=lambda x: x["timestamp"])

    # Sliding-window sequences
    sequences = []
    for uid, events in user_data.items():
        for i in range(len(events) - SEQ_LEN):
            window = events[i : i + SEQ_LEN + 1]
            inp, tgt = window[:-1], window[-1]
            action_ids  = [ACTION2IDX.get(e["action"], 1) for e in inp]
            prod_ids    = [product2idx.get(e["product_id"], 0) for e in inp]
            target_cls  = ACTION2IDX.get(tgt["action"], 1) - 1   # 0..7
            sequences.append({"action_ids": action_ids,
                               "product_ids": prod_ids,
                               "target": target_cls})

    random.shuffle(sequences)
    n = len(sequences)
    n_tr = int(n * 0.7)
    n_va = int(n * 0.15)
    train = sequences[:n_tr]
    val   = sequences[n_tr : n_tr + n_va]
    test  = sequences[n_tr + n_va:]

    # Class distribution in train
    dist = Counter(s["target"] for s in train)
    print(f"  Sequences: {n} total → {len(train)} train / {len(val)} val / {len(test)} test")
    print(f"  Products : {num_products} | Actions: {NUM_CLASSES}")
    print(f"  Train class dist: {dict(sorted(dist.items()))}")

    # Compute inverse-frequency class weights for imbalanced data
    total_samples = sum(dist.values())
    class_weights = torch.zeros(NUM_CLASSES)
    for cls_id in range(NUM_CLASSES):
        count = dist.get(cls_id, 1)
        class_weights[cls_id] = total_samples / (NUM_CLASSES * count)
    print(f"  Class weights: {[f'{w:.2f}' for w in class_weights.tolist()]}")

    return train, val, test, num_products, product2idx, class_weights


# ──────────────────────────────────────────────
# Training
# ──────────────────────────────────────────────
def train_one_model(model, train_loader, val_loader, device, name, class_weights=None):
    opt = torch.optim.Adam(model.parameters(), lr=LR, weight_decay=1e-5)
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, patience=5, factor=0.5)
    if class_weights is not None:
        crit = nn.CrossEntropyLoss(weight=class_weights.to(device))
    else:
        crit = nn.CrossEntropyLoss()

    best_loss, best_acc, patience_cnt = float("inf"), 0.0, 0
    hist = {"train_loss": [], "val_loss": [], "train_acc": [], "val_acc": []}
    ckpt_path = CKPT_DIR / f"{name.lower()}_best.pt"

    for ep in range(EPOCHS):
        # ── Train ──
        model.train()
        tot_loss, correct, total = 0.0, 0, 0
        for a, p, t in train_loader:
            a, p, t = a.to(device), p.to(device), t.to(device)
            opt.zero_grad()
            logits = model(a, p)
            loss = crit(logits, t)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            tot_loss += loss.item() * t.size(0)
            correct  += (logits.argmax(-1) == t).sum().item()
            total    += t.size(0)
        tr_loss = tot_loss / total
        tr_acc  = correct / total

        # ── Val ──
        model.eval()
        v_loss, v_correct, v_total = 0.0, 0, 0
        with torch.no_grad():
            for a, p, t in val_loader:
                a, p, t = a.to(device), p.to(device), t.to(device)
                logits = model(a, p)
                v_loss    += crit(logits, t).item() * t.size(0)
                v_correct += (logits.argmax(-1) == t).sum().item()
                v_total   += t.size(0)
        va_loss = v_loss / v_total
        va_acc  = v_correct / v_total
        sched.step(va_loss)

        hist["train_loss"].append(tr_loss)
        hist["val_loss"].append(va_loss)
        hist["train_acc"].append(tr_acc)
        hist["val_acc"].append(va_acc)

        tag = ""
        if va_loss < best_loss:
            best_loss, best_acc, patience_cnt = va_loss, va_acc, 0
            torch.save({"state_dict": model.state_dict(),
                         "model_name": name, "epoch": ep + 1,
                         "val_loss": va_loss, "val_acc": va_acc}, ckpt_path)
            tag = " 💾"
        else:
            patience_cnt += 1

        if (ep + 1) % 5 == 0 or tag:
            print(f"  Ep {ep+1:3d}/{EPOCHS} | "
                  f"TrL {tr_loss:.4f} TrA {tr_acc:.4f} | "
                  f"VaL {va_loss:.4f} VaA {va_acc:.4f}{tag}")

        if patience_cnt >= PATIENCE:
            print(f"  ⏹  Early stop at epoch {ep+1}")
            break

    return hist, best_loss, best_acc, ckpt_path


# ──────────────────────────────────────────────
# Evaluation
# ──────────────────────────────────────────────
def evaluate(model, loader, device):
    model.eval()
    preds, targets = [], []
    with torch.no_grad():
        for a, p, t in loader:
            a, p = a.to(device), p.to(device)
            preds.extend(model(a, p).argmax(-1).cpu().numpy())
            targets.extend(t.numpy())
    return np.array(preds), np.array(targets)


def metrics(preds, targets):
    return {
        "accuracy":    accuracy_score(targets, preds),
        "f1_macro":    f1_score(targets, preds, average="macro",    zero_division=0),
        "f1_weighted": f1_score(targets, preds, average="weighted", zero_division=0),
        "precision":   precision_score(targets, preds, average="macro", zero_division=0),
        "recall":      recall_score(targets, preds, average="macro",    zero_division=0),
        "cm":          confusion_matrix(targets, preds),
        "report":      classification_report(targets, preds,
                           target_names=ACTIONS, zero_division=0),
    }


# ──────────────────────────────────────────────
# Plots
# ──────────────────────────────────────────────
COLORS = {"RNN": "#ef4444", "LSTM": "#3b82f6", "BiLSTM": "#10b981"}


def _setup():
    plt.style.use("dark_background")
    os.makedirs(PLOT_DIR, exist_ok=True)


def plot_loss(all_h, names):
    _setup()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle("Training & Validation Loss  —  RNN vs LSTM vs BiLSTM",
                 fontsize=14, fontweight="bold")
    for n in names:
        c = COLORS[n]
        a1.plot(all_h[n]["train_loss"], color=c, label=n, linewidth=2)
        a2.plot(all_h[n]["val_loss"],   color=c, label=n, linewidth=2)
    a1.set(title="Train Loss", xlabel="Epoch", ylabel="Loss"); a1.legend(); a1.grid(alpha=.3)
    a2.set(title="Val Loss",   xlabel="Epoch", ylabel="Loss"); a2.legend(); a2.grid(alpha=.3)
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "loss_curves.png", dpi=150, bbox_inches="tight")
    plt.close()


def plot_accuracy(all_h, all_m, names):
    _setup()
    fig, ax = plt.subplots(figsize=(8, 5))
    x = np.arange(len(names))
    w = 0.35
    train_acc = [all_h[n]["train_acc"][-1] for n in names]
    test_acc  = [all_m[n]["accuracy"]           for n in names]
    ax.bar(x - w/2, train_acc, w, label="Train", color=[COLORS[n] for n in names], alpha=.6)
    bars = ax.bar(x + w/2, test_acc, w, label="Test", color=[COLORS[n] for n in names])
    for b in bars:
        ax.text(b.get_x() + b.get_width()/2, b.get_height() + .008,
                f"{b.get_height():.3f}", ha="center", fontsize=10, fontweight="bold")
    ax.set(title="Accuracy Comparison", ylabel="Accuracy", xticks=x)
    ax.set_xticklabels(names); ax.legend(); ax.grid(axis="y", alpha=.3)
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "accuracy_comparison.png", dpi=150, bbox_inches="tight")
    plt.close()


def plot_f1(all_m, names):
    _setup()
    fig, ax = plt.subplots(figsize=(8, 5))
    x = np.arange(len(names)); w = 0.35
    ax.bar(x - w/2, [all_m[n]["f1_macro"]    for n in names], w,
           label="Macro F1", color=[COLORS[n] for n in names], alpha=.6)
    bars = ax.bar(x + w/2, [all_m[n]["f1_weighted"] for n in names], w,
                  label="Weighted F1", color=[COLORS[n] for n in names])
    for b in bars:
        ax.text(b.get_x() + b.get_width()/2, b.get_height() + .008,
                f"{b.get_height():.3f}", ha="center", fontsize=10, fontweight="bold")
    ax.set(title="F1 Score Comparison", ylabel="F1", xticks=x)
    ax.set_xticklabels(names); ax.legend(); ax.grid(axis="y", alpha=.3)
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "f1_comparison.png", dpi=150, bbox_inches="tight")
    plt.close()


def plot_confusion(all_m, names):
    _setup()
    fig, axes = plt.subplots(1, 3, figsize=(20, 6))
    fig.suptitle("Confusion Matrices", fontsize=14, fontweight="bold")
    for i, n in enumerate(names):
        cm = all_m[n]["cm"]
        im = axes[i].imshow(cm, cmap="Blues")
        axes[i].set_title(n, fontsize=13, color=COLORS[n], fontweight="bold")
        axes[i].set_xlabel("Predicted"); axes[i].set_ylabel("Actual")
        axes[i].set_xticks(range(len(ACTIONS)))
        axes[i].set_yticks(range(len(ACTIONS)))
        axes[i].set_xticklabels(ACTIONS, rotation=45, fontsize=7)
        axes[i].set_yticklabels(ACTIONS, fontsize=7)
        for (r, c_), v in np.ndenumerate(cm):
            axes[i].text(c_, r, f"{v}", ha="center", va="center",
                         color="white" if v > cm.max()/2 else "black", fontsize=7)
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "confusion_matrices.png", dpi=150, bbox_inches="tight")
    plt.close()


def plot_radar(all_m, names):
    _setup()
    fig, ax = plt.subplots(figsize=(10, 5))
    mkeys = ["accuracy", "f1_macro", "f1_weighted", "precision", "recall"]
    mlabels = ["Accuracy", "F1 Macro", "F1 Weighted", "Precision", "Recall"]
    for n in names:
        vals = [all_m[n][k] for k in mkeys]
        ax.plot(mlabels, vals, "o-", color=COLORS[n], label=n, linewidth=2, markersize=8)
    ax.set(title="All Metrics Comparison", ylabel="Score", ylim=(0, 1.05))
    ax.legend(); ax.grid(alpha=.3)
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "model_comparison.png", dpi=150, bbox_inches="tight")
    plt.close()


def plot_train_acc(all_h, names):
    _setup()
    fig, ax = plt.subplots(figsize=(10, 5))
    for n in names:
        ax.plot(all_h[n]["train_acc"], color=COLORS[n], label=f"{n} Train", linewidth=2)
        ax.plot(all_h[n]["val_acc"], "--", color=COLORS[n], label=f"{n} Val", linewidth=1.5)
    ax.set(title="Accuracy Over Epochs", xlabel="Epoch", ylabel="Accuracy")
    ax.legend(); ax.grid(alpha=.3)
    plt.tight_layout()
    plt.savefig(PLOT_DIR / "accuracy_curves.png", dpi=150, bbox_inches="tight")
    plt.close()


# ──────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────
def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  🧪 Training & Comparing: RNN vs LSTM vs BiLSTM        ║")
    print("║  Task: Next-Action Prediction (8-class classification)  ║")
    print("╚══════════════════════════════════════════════════════════╝")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"\n🖥️  Device: {device}")
    CKPT_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1 — Data
    print("\n📥 Loading data_user500.csv ...")
    train, val, test, num_prod, product2idx, class_weights = load_and_preprocess(CSV_PATH)
    tr_dl = DataLoader(BehaviorDataset(train), BATCH_SIZE, shuffle=True)
    va_dl = DataLoader(BehaviorDataset(val),   BATCH_SIZE)
    te_dl = DataLoader(BehaviorDataset(test),  BATCH_SIZE)

    # 2 — Models
    specs = [("RNN", BehaviorRNN), ("LSTM", BehaviorLSTM), ("BiLSTM", BehaviorBiLSTM)]
    all_h, all_m, all_r, names = {}, {}, {}, []

    for name, Cls in specs:
        print(f"\n{'═'*60}")
        print(f"🧠 [{name}] Training ...")
        print(f"{'═'*60}")
        model = Cls(num_actions=NUM_ACTIONS_EMB, num_products=num_prod,
                     embed_dim=EMBED_DIM, hidden_dim=HIDDEN_DIM,
                     num_layers=NUM_LAYERS, dropout=DROPOUT).to(device)
        params = sum(p.numel() for p in model.parameters())
        print(f"  Parameters: {params:,}")

        t0 = time.time()
        hist, bl, ba, ckpt = train_one_model(model, tr_dl, va_dl, device, name, class_weights)
        elapsed = time.time() - t0
        print(f"  ✅ Done in {elapsed:.1f}s  |  Best val_loss={bl:.4f}  acc={ba:.4f}")

        # reload best & evaluate
        sd = torch.load(ckpt, map_location=device)
        model.load_state_dict(sd["state_dict"])
        pr, tg = evaluate(model, te_dl, device)
        m = metrics(pr, tg)

        print(f"\n  📊 Test → Acc={m['accuracy']:.4f}  F1m={m['f1_macro']:.4f}  "
              f"F1w={m['f1_weighted']:.4f}  P={m['precision']:.4f}  R={m['recall']:.4f}")
        print(m["report"])

        all_h[name] = hist
        all_m[name] = m
        all_r[name] = {"accuracy": m["accuracy"], "f1_macro": m["f1_macro"],
                       "f1_weighted": m["f1_weighted"], "precision": m["precision"],
                       "recall": m["recall"], "params": params, "time": elapsed,
                       "val_loss": bl, "val_acc": ba}
        names.append(name)

    # 3 — Plots
    print(f"\n{'═'*60}")
    print("📊 Generating comparison plots →  frontend/img/plots/")
    print(f"{'═'*60}")
    plot_loss(all_h, names)
    plot_accuracy(all_h, all_m, names)
    plot_f1(all_m, names)
    plot_confusion(all_m, names)
    plot_radar(all_m, names)
    plot_train_acc(all_h, names)
    print("  ✅ 6 plots saved")

    # 4 — Select model_best
    print(f"\n{'═'*60}")
    print("🏆 Selecting model_best ...")
    print(f"{'═'*60}")
    scores = {}
    for n in names:
        s = 0.5*all_r[n]["accuracy"] + 0.3*all_r[n]["f1_weighted"] + 0.2*all_r[n]["f1_macro"]
        scores[n] = round(s, 5)
        print(f"  {n:8s}  composite = {s:.5f}")

    best = max(scores, key=scores.get)
    print(f"\n  🏆 model_best = {best}  (score {scores[best]:.5f})")
    shutil.copy2(CKPT_DIR / f"{best.lower()}_best.pt", CKPT_DIR / "model_best.pt")

    # Save metadata alongside checkpoint so predictor can restore it
    meta = {"model_best": best, "num_actions_emb": NUM_ACTIONS_EMB,
            "num_products": num_prod, "product2idx": product2idx,
            "action2idx": ACTION2IDX, "actions": ACTIONS,
            "embed_dim": EMBED_DIM, "hidden_dim": HIDDEN_DIM,
            "num_layers": NUM_LAYERS, "dropout": DROPOUT}
    torch.save(meta, CKPT_DIR / "model_meta.pt")

    # 5 — Results JSON (for frontend)
    rj = {"model_best": best, "models": {}, "scores": scores,
          "actions": ACTIONS, "num_products": num_prod}
    for n in names:
        r = dict(all_r[n])
        r.pop("val_loss", None)
        rj["models"][n] = r
    with open(RESULTS_DIR / "comparison_results.json", "w") as f:
        json.dump(rj, f, indent=2, default=str)
    print(f"  📋 comparison_results.json saved")

    # 6 — Verbal evaluation
    print(f"""
╔══════════════════════════════════════════════════════════╗
║               📝 ĐÁNH GIÁ MÔ HÌNH                       ║
╠══════════════════════════════════════════════════════════╣
║ Bài toán: Dự đoán hành vi tiếp theo (next-action)       ║
║ Dữ liệu: 500 users × 8 behaviors (data_user500.csv)     ║
╠══════════════════════════════════════════════════════════╣
║                                                          ║
║  1. RNN (Vanilla RNN)                                    ║
║     Accuracy : {all_r['RNN']['accuracy']:.4f}                                    ║
║     F1 Macro : {all_r['RNN']['f1_macro']:.4f}                                    ║
║     Ưu điểm : Đơn giản, ít tham số, train nhanh         ║
║     Nhược   : Vanishing gradient → kém với chuỗi dài    ║
║                                                          ║
║  2. LSTM                                                 ║
║     Accuracy : {all_r['LSTM']['accuracy']:.4f}                                   ║
║     F1 Macro : {all_r['LSTM']['f1_macro']:.4f}                                   ║
║     Ưu điểm : Cell state giải quyết vanishing gradient   ║
║     Nhược   : Tham số nhiều hơn RNN, train chậm hơn     ║
║                                                          ║
║  3. BiLSTM                                               ║
║     Accuracy : {all_r['BiLSTM']['accuracy']:.4f}                                 ║
║     F1 Macro : {all_r['BiLSTM']['f1_macro']:.4f}                                 ║
║     Ưu điểm : Đọc context 2 chiều, bắt pattern tốt      ║
║     Nhược   : Tham số gấp đôi LSTM, chậm nhất            ║
║                                                          ║
║  🏆 Kết luận: {best:8s} → model_best                     ║
║     (composite score = {scores[best]:.5f})                ║
╚══════════════════════════════════════════════════════════╝
""")

    # Summary table
    print(f"{'Model':^10}│{'Accuracy':^10}│{'F1 Macro':^10}│{'F1 Wtd':^10}│{'Params':^10}│{'Time':^8}")
    print("─"*62)
    for n in names:
        r = all_r[n]
        mark = " 🏆" if n == best else ""
        print(f"{n:^10}│{r['accuracy']:^10.4f}│{r['f1_macro']:^10.4f}│"
              f"{r['f1_weighted']:^10.4f}│{r['params']:^10,}│{r['time']:^6.1f}s{mark}")


if __name__ == "__main__":
    main()
