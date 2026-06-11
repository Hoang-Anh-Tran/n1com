"""
Custom BiTransformer Encoder — Embedding Model tự xây bằng PyTorch.
Architecture: BERT-style Bidirectional Transformer Encoder.

Input:  token_ids (B, T)
Output: sentence_embedding (B, hidden_dim) — L2 normalized
"""
import math
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional

from ai.models.config import ENCODER_CONFIG, PAD_ID


# ── Positional Encoding ────────────────────────────────────────────────────────

class SinusoidalPositionalEncoding(nn.Module):
    """
    Sinusoidal positional encoding (không cần học — fixed).
    PE(pos, 2i)   = sin(pos / 10000^(2i/d_model))
    PE(pos, 2i+1) = cos(pos / 10000^(2i/d_model))
    """
    def __init__(self, d_model: int, max_len: int = 512, dropout: float = 0.1):
        super().__init__()
        self.dropout = nn.Dropout(p=dropout)

        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(
            torch.arange(0, d_model, 2, dtype=torch.float)
            * -(math.log(10000.0) / d_model)
        )
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0)  # (1, max_len, d_model)
        self.register_buffer("pe", pe)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """x: (B, T, d_model)"""
        x = x + self.pe[:, : x.size(1)]
        return self.dropout(x)


# ── Multi-Head Self-Attention ──────────────────────────────────────────────────

class MultiHeadSelfAttention(nn.Module):
    """Scaled Dot-Product Multi-Head Attention — tự implement."""

    def __init__(self, d_model: int, num_heads: int, dropout: float = 0.1):
        super().__init__()
        assert d_model % num_heads == 0, f"d_model ({d_model}) phải chia hết cho num_heads ({num_heads})"

        self.d_model = d_model
        self.num_heads = num_heads
        self.d_k = d_model // num_heads  # dim per head

        self.W_q = nn.Linear(d_model, d_model, bias=False)
        self.W_k = nn.Linear(d_model, d_model, bias=False)
        self.W_v = nn.Linear(d_model, d_model, bias=False)
        self.W_o = nn.Linear(d_model, d_model)
        self.dropout = nn.Dropout(dropout)
        self.scale = math.sqrt(self.d_k)

    def forward(
        self,
        x: torch.Tensor,
        mask: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """
        x:    (B, T, d_model)
        mask: (B, 1, 1, T) — attention mask (0 = padding, 1 = valid)
        Returns: (B, T, d_model)
        """
        B, T, _ = x.shape

        # Project → reshape to (B, num_heads, T, d_k)
        Q = self.W_q(x).view(B, T, self.num_heads, self.d_k).transpose(1, 2)
        K = self.W_k(x).view(B, T, self.num_heads, self.d_k).transpose(1, 2)
        V = self.W_v(x).view(B, T, self.num_heads, self.d_k).transpose(1, 2)

        # Scaled dot-product attention
        scores = torch.matmul(Q, K.transpose(-2, -1)) / self.scale  # (B, H, T, T)

        if mask is not None:
            # mask: (B, 1, 1, T) — broadcast over heads và query positions
            scores = scores.masked_fill(mask == 0, float("-inf"))

        attn_weights = F.softmax(scores, dim=-1)
        attn_weights = self.dropout(attn_weights)

        context = torch.matmul(attn_weights, V)  # (B, H, T, d_k)
        context = context.transpose(1, 2).contiguous().view(B, T, self.d_model)
        return self.W_o(context)


# ── Feed-Forward Network ───────────────────────────────────────────────────────

class FeedForward(nn.Module):
    """Position-wise FFN: Linear → GELU → Dropout → Linear."""

    def __init__(self, d_model: int, d_ff: int, dropout: float = 0.1):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(d_model, d_ff),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_ff, d_model),
            nn.Dropout(dropout),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


# ── Encoder Layer ──────────────────────────────────────────────────────────────

class EncoderLayer(nn.Module):
    """Single Transformer Encoder Layer: Self-Attn + FFN với Pre-LayerNorm."""

    def __init__(self, d_model: int, num_heads: int, d_ff: int, dropout: float = 0.1):
        super().__init__()
        self.self_attn = MultiHeadSelfAttention(d_model, num_heads, dropout)
        self.ffn = FeedForward(d_model, d_ff, dropout)
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor, mask: Optional[torch.Tensor] = None) -> torch.Tensor:
        # Pre-LN + Self-Attention + Residual
        x = x + self.dropout(self.self_attn(self.norm1(x), mask))
        # Pre-LN + FFN + Residual
        x = x + self.ffn(self.norm2(x))
        return x


# ── Full Encoder Model ─────────────────────────────────────────────────────────

class BiTransformerEncoder(nn.Module):
    """
    Bidirectional Transformer Encoder.
    Dùng để encode text thành fixed-size embedding vector.

    Architecture:
      Token Embedding + Positional Encoding
      → N × EncoderLayer (Multi-Head Attn + FFN)
      → Mean Pooling (weighted by attention mask)
      → LayerNorm
      → L2 Normalize (optional)
    """

    def __init__(self, config: dict = None):
        super().__init__()
        cfg = config or ENCODER_CONFIG

        self.hidden_dim = cfg["hidden_dim"]
        self.normalize_output = cfg.get("normalize_output", True)
        self.pad_id = cfg.get("pad_id", PAD_ID)

        # Token embedding
        self.token_embedding = nn.Embedding(
            cfg["vocab_size"], cfg["hidden_dim"], padding_idx=self.pad_id
        )
        # Positional encoding
        self.pos_encoding = SinusoidalPositionalEncoding(
            cfg["hidden_dim"], cfg["max_seq_len"], cfg["dropout"]
        )
        # Transformer layers
        self.layers = nn.ModuleList([
            EncoderLayer(
                d_model=cfg["hidden_dim"],
                num_heads=cfg["num_heads"],
                d_ff=cfg["ffn_dim"],
                dropout=cfg["dropout"],
            )
            for _ in range(cfg["num_layers"])
        ])
        # Output norm
        self.output_norm = nn.LayerNorm(cfg["hidden_dim"])

        # Init weights
        self._init_weights()

    def _init_weights(self):
        for module in self.modules():
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)
            elif isinstance(module, nn.Embedding):
                nn.init.normal_(module.weight, mean=0, std=0.02)
                if module.padding_idx is not None:
                    module.weight.data[module.padding_idx].zero_()

    def make_padding_mask(self, input_ids: torch.Tensor) -> torch.Tensor:
        """
        input_ids: (B, T)
        Returns: (B, 1, 1, T) — 0 ở vị trí padding, 1 ở vị trí real token
        """
        mask = (input_ids != self.pad_id).unsqueeze(1).unsqueeze(2)
        return mask  # (B, 1, 1, T)

    def forward(
        self,
        input_ids: torch.Tensor,
        attention_mask: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """
        input_ids:       (B, T) — token ids
        attention_mask:  (B, T) — 1 for real tokens, 0 for padding (optional)
        Returns:         (B, hidden_dim) — sentence embeddings
        """
        # Build mask for attention
        if attention_mask is None:
            attn_mask = self.make_padding_mask(input_ids)  # (B, 1, 1, T)
        else:
            attn_mask = attention_mask.unsqueeze(1).unsqueeze(2)  # (B, 1, 1, T)

        # Token embeddings
        x = self.token_embedding(input_ids)          # (B, T, hidden_dim)
        x = self.pos_encoding(x)                     # (B, T, hidden_dim)

        # Pass through encoder layers
        for layer in self.layers:
            x = layer(x, attn_mask)                  # (B, T, hidden_dim)

        x = self.output_norm(x)                      # (B, T, hidden_dim)

        # Mean pooling — weighted by attention mask (bỏ qua padding)
        if attention_mask is None:
            pool_mask = (input_ids != self.pad_id).float().unsqueeze(-1)  # (B, T, 1)
        else:
            pool_mask = attention_mask.float().unsqueeze(-1)               # (B, T, 1)

        sum_embeddings = (x * pool_mask).sum(dim=1)  # (B, hidden_dim)
        count = pool_mask.sum(dim=1).clamp(min=1e-9)  # (B, 1)
        pooled = sum_embeddings / count               # (B, hidden_dim)

        # L2 normalize → cosine similarity = dot product
        if self.normalize_output:
            pooled = F.normalize(pooled, p=2, dim=-1)

        return pooled

    def count_parameters(self) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


# ── Factory ────────────────────────────────────────────────────────────────────

def build_encoder(config: dict = None) -> BiTransformerEncoder:
    """Build encoder model từ config."""
    model = BiTransformerEncoder(config or ENCODER_CONFIG)
    n_params = model.count_parameters()
    print(f"[Encoder] Built BiTransformerEncoder: {n_params:,} parameters")
    return model


def load_encoder(checkpoint_path: str, device: str = None) -> BiTransformerEncoder:
    """Load encoder từ checkpoint."""
    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"

    ckpt = torch.load(checkpoint_path, map_location=device)
    config = ckpt.get("config", ENCODER_CONFIG)
    model = BiTransformerEncoder(config)
    model.load_state_dict(ckpt["model_state_dict"])
    model.to(device)
    model.eval()

    epoch = ckpt.get("epoch", "?")
    loss = ckpt.get("best_val_loss", "?")
    print(f"[Encoder] Loaded from {checkpoint_path} (epoch={epoch}, val_loss={loss:.4f})" if isinstance(loss, float) else f"[Encoder] Loaded from {checkpoint_path}")
    return model
