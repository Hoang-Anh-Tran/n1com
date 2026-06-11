"""
Custom GPT-style Transformer Generator — tự xây bằng PyTorch.
Architecture: Decoder-only Transformer (causal LM như GPT-2).

Input:  token_ids (B, T)        — prompt tokens
Output: logits (B, T, vocab_size) — next token predictions
        hoặc generated_ids (B, T') trong inference mode
"""
import math
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional, List, Tuple

from ai.models.config import GENERATOR_CONFIG, PAD_ID, BOS_ID, EOS_ID


# ── Causal Positional Encoding ────────────────────────────────────────────────

class LearnedPositionalEncoding(nn.Module):
    """
    Learned positional embeddings (như GPT-2).
    Không dùng sinusoidal — học từ dữ liệu.
    """
    def __init__(self, d_model: int, max_len: int, dropout: float = 0.1):
        super().__init__()
        self.pe = nn.Embedding(max_len, d_model)
        self.dropout = nn.Dropout(p=dropout)
        self.max_len = max_len

    def forward(self, x: torch.Tensor, offset: int = 0) -> torch.Tensor:
        """x: (B, T, d_model)"""
        T = x.size(1)
        positions = torch.arange(offset, offset + T, device=x.device)
        return self.dropout(x + self.pe(positions))


# ── Causal Multi-Head Self-Attention ─────────────────────────────────────────

class CausalSelfAttention(nn.Module):
    """
    Multi-Head Self-Attention với causal mask.
    Token tại vị trí i chỉ attend được đến các vị trí ≤ i (autoregressive).
    """

    def __init__(self, d_model: int, num_heads: int, dropout: float = 0.1, max_len: int = 1024):
        super().__init__()
        assert d_model % num_heads == 0

        self.d_model = d_model
        self.num_heads = num_heads
        self.d_k = d_model // num_heads

        self.W_qkv = nn.Linear(d_model, 3 * d_model, bias=False)  # Fused QKV projection
        self.W_o = nn.Linear(d_model, d_model)
        self.attn_dropout = nn.Dropout(dropout)
        self.resid_dropout = nn.Dropout(dropout)
        self.scale = math.sqrt(self.d_k)

        # Causal mask — upper triangular = -inf
        causal = torch.tril(torch.ones(max_len, max_len)).view(1, 1, max_len, max_len)
        self.register_buffer("causal_mask", causal)

    def forward(
        self,
        x: torch.Tensor,
        padding_mask: Optional[torch.Tensor] = None,
        past_kv: Optional[Tuple[torch.Tensor, torch.Tensor]] = None,
    ) -> Tuple[torch.Tensor, Tuple[torch.Tensor, torch.Tensor]]:
        """
        x:            (B, T, d_model)
        padding_mask: (B, T) — 1=real, 0=padding (optional)
        past_kv:      cached (K, V) from previous steps for fast inference
        Returns:      (output, (K, V)) — K,V for caching
        """
        B, T, _ = x.shape

        # Fused QKV
        qkv = self.W_qkv(x)  # (B, T, 3*d_model)
        Q, K, V = qkv.split(self.d_model, dim=-1)

        # Reshape to (B, H, T, d_k)
        Q = Q.view(B, T, self.num_heads, self.d_k).transpose(1, 2)
        K = K.view(B, T, self.num_heads, self.d_k).transpose(1, 2)
        V = V.view(B, T, self.num_heads, self.d_k).transpose(1, 2)

        # Append past K, V (KV cache for fast inference)
        if past_kv is not None:
            past_K, past_V = past_kv
            K = torch.cat([past_K, K], dim=2)
            V = torch.cat([past_V, V], dim=2)

        current_kv = (K, V)
        T_kv = K.size(2)  # full sequence length including past

        # Scaled dot-product attention
        scores = torch.matmul(Q, K.transpose(-2, -1)) / self.scale  # (B, H, T, T_kv)

        # Apply causal mask
        causal = self.causal_mask[:, :, :T, :T_kv]
        scores = scores.masked_fill(causal == 0, float("-inf"))

        # Apply padding mask
        if padding_mask is not None:
            pad = padding_mask[:, :T_kv].unsqueeze(1).unsqueeze(2)  # (B, 1, 1, T_kv)
            scores = scores.masked_fill(pad == 0, float("-inf"))

        attn = F.softmax(scores, dim=-1)
        attn = torch.nan_to_num(attn, nan=0.0)  # Handle full-padding edge case
        attn = self.attn_dropout(attn)

        out = torch.matmul(attn, V)  # (B, H, T, d_k)
        out = out.transpose(1, 2).contiguous().view(B, T, self.d_model)
        out = self.resid_dropout(self.W_o(out))
        return out, current_kv


# ── Decoder Layer ─────────────────────────────────────────────────────────────

class DecoderLayer(nn.Module):
    """Single GPT-style Transformer Decoder Layer (Pre-LayerNorm)."""

    def __init__(self, d_model: int, num_heads: int, d_ff: int, dropout: float, max_len: int):
        super().__init__()
        self.attn = CausalSelfAttention(d_model, num_heads, dropout, max_len)
        self.ffn = nn.Sequential(
            nn.Linear(d_model, d_ff),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_ff, d_model),
            nn.Dropout(dropout),
        )
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)

    def forward(
        self,
        x: torch.Tensor,
        padding_mask: Optional[torch.Tensor] = None,
        past_kv: Optional[Tuple] = None,
    ) -> Tuple[torch.Tensor, Tuple]:
        # Self-Attention (Pre-LN)
        attn_out, kv = self.attn(self.norm1(x), padding_mask, past_kv)
        x = x + attn_out
        # FFN (Pre-LN)
        x = x + self.ffn(self.norm2(x))
        return x, kv


# ── Full Generator Model ──────────────────────────────────────────────────────

class GPTGenerator(nn.Module):
    """
    GPT-style Causal Language Model.
    Dùng để generate câu trả lời từ context + question.

    Architecture:
      Token Embedding + Learned Positional Encoding
      → N × DecoderLayer (Causal Self-Attention + FFN)
      → LayerNorm
      → Linear head → vocab logits
    """

    def __init__(self, config: dict = None):
        super().__init__()
        cfg = config or GENERATOR_CONFIG

        self.hidden_dim = cfg["hidden_dim"]
        self.vocab_size = cfg["vocab_size"]
        self.max_seq_len = cfg["max_seq_len"]
        self.pad_id = cfg.get("pad_id", PAD_ID)
        self.bos_id = cfg.get("bos_id", BOS_ID)
        self.eos_id = cfg.get("eos_id", EOS_ID)
        self.num_layers = cfg["num_layers"]

        # Embeddings
        self.token_embedding = nn.Embedding(cfg["vocab_size"], cfg["hidden_dim"])
        self.pos_encoding = LearnedPositionalEncoding(
            cfg["hidden_dim"], cfg["max_seq_len"], cfg["dropout"]
        )
        self.emb_dropout = nn.Dropout(cfg["dropout"])

        # Transformer layers
        self.layers = nn.ModuleList([
            DecoderLayer(
                d_model=cfg["hidden_dim"],
                num_heads=cfg["num_heads"],
                d_ff=cfg["ffn_dim"],
                dropout=cfg["dropout"],
                max_len=cfg["max_seq_len"],
            )
            for _ in range(cfg["num_layers"])
        ])

        self.final_norm = nn.LayerNorm(cfg["hidden_dim"])

        # Language model head — weight tying với token embedding
        self.lm_head = nn.Linear(cfg["hidden_dim"], cfg["vocab_size"], bias=False)
        self.lm_head.weight = self.token_embedding.weight  # Weight tying

        self._init_weights()

    def _init_weights(self):
        for name, module in self.named_modules():
            if isinstance(module, nn.Linear):
                std = 0.02 / math.sqrt(2 * self.num_layers) if "W_o" in name else 0.02
                nn.init.normal_(module.weight, mean=0, std=std)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)
            elif isinstance(module, nn.Embedding):
                nn.init.normal_(module.weight, mean=0, std=0.02)

    def forward(
        self,
        input_ids: torch.Tensor,
        attention_mask: Optional[torch.Tensor] = None,
        labels: Optional[torch.Tensor] = None,
    ) -> dict:
        """
        input_ids:       (B, T) — token ids
        attention_mask:  (B, T) — 1=real, 0=pad (optional)
        labels:          (B, T) — target ids for loss (optional)
        Returns: dict với 'logits' và 'loss' (nếu labels được cung cấp)
        """
        B, T = input_ids.shape
        assert T <= self.max_seq_len, f"Sequence too long: {T} > {self.max_seq_len}"

        # Token + positional embeddings
        x = self.token_embedding(input_ids)   # (B, T, H)
        x = self.pos_encoding(x)
        x = self.emb_dropout(x)

        # Pass through decoder layers (no KV cache in training)
        for layer in self.layers:
            x, _ = layer(x, attention_mask)

        x = self.final_norm(x)                 # (B, T, H)
        logits = self.lm_head(x)               # (B, T, V)

        result = {"logits": logits}

        if labels is not None:
            # Causal LM loss: shift logits và labels
            shift_logits = logits[:, :-1, :].contiguous()
            shift_labels = labels[:, 1:].contiguous()
            loss = F.cross_entropy(
                shift_logits.view(-1, self.vocab_size),
                shift_labels.view(-1),
                ignore_index=self.pad_id,
            )
            result["loss"] = loss

        return result

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 256,
        temperature: float = 0.7,
        top_k: int = 40,
        top_p: float = 0.9,
        repetition_penalty: float = 1.2,
    ) -> List[int]:
        """
        Autoregressive generation với top-k + nucleus sampling.
        
        prompt_ids: (1, T) — tensor của prompt token ids
        Returns: List[int] — generated token ids (không kể prompt)
        """
        self.eval()
        device = prompt_ids.device
        generated = prompt_ids.tolist()[0]  # start with prompt
        past_kvs = [None] * self.num_layers

        # First forward pass (full prompt)
        x = self.token_embedding(prompt_ids)
        x = self.pos_encoding(x)
        layer_kvs = []
        for layer in self.layers:
            x, kv = layer(x, past_kv=None)
            layer_kvs.append(kv)

        x = self.final_norm(x)
        next_logits = self.lm_head(x[:, -1, :])  # (1, V)

        for step in range(max_new_tokens):
            # Repetition penalty — mạnh tay hơn để tránh lặp từ (nguồn gốc của "bạn bạn bạn")
            if repetition_penalty != 1.0:
                for token_id in set(generated):
                    if next_logits[0, token_id] > 0:
                        next_logits[0, token_id] /= repetition_penalty
                    else:
                        next_logits[0, token_id] *= repetition_penalty
                
                # Penalty cực mạnh cho chính token vừa sinh ra ngay lập tức
                if len(generated) > 0:
                    last_token = generated[-1]
                    next_logits[0, last_token] -= 5.0 # Khấu trừ thẳng vào logit

            # Temperature scaling
            logits = next_logits / max(temperature, 1e-8)

            # Top-k filtering
            if top_k > 0:
                top_k_val = min(top_k, logits.size(-1))
                kth_val = torch.topk(logits, top_k_val).values[:, -1, None]
                logits = logits.masked_fill(logits < kth_val, float("-inf"))

            # Nucleus (top-p) filtering
            if top_p < 1.0:
                sorted_logits, sorted_idx = torch.sort(logits, descending=True)
                cumulative_probs = torch.cumsum(F.softmax(sorted_logits, dim=-1), dim=-1)
                sorted_indices_to_remove = cumulative_probs - F.softmax(sorted_logits, dim=-1) > top_p
                sorted_logits[sorted_indices_to_remove] = float("-inf")
                logits = torch.zeros_like(logits).scatter_(1, sorted_idx, sorted_logits)

            # Sample next token
            probs = F.softmax(logits, dim=-1)
            next_token = torch.multinomial(probs, num_samples=1).item()

            if next_token == self.eos_id:
                break

            generated.append(next_token)

            # Incremental forward (chỉ process 1 token mới với KV cache)
            next_input = torch.tensor([[next_token]], device=device)
            x = self.token_embedding(next_input)
            x = self.pos_encoding(x, offset=len(generated) - 1)

            new_layer_kvs = []
            for i, layer in enumerate(self.layers):
                x, kv = layer(x, past_kv=layer_kvs[i])
                new_layer_kvs.append(kv)
            layer_kvs = new_layer_kvs

            x = self.final_norm(x)
            next_logits = self.lm_head(x[:, -1, :])

        # Return only the newly generated tokens (không kể prompt)
        return generated[prompt_ids.size(1):]

    def count_parameters(self) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


# ── Factory ───────────────────────────────────────────────────────────────────

def build_generator(config: dict = None) -> GPTGenerator:
    """Build generator model từ config."""
    model = GPTGenerator(config or GENERATOR_CONFIG)
    n_params = model.count_parameters()
    print(f"[Generator] Built GPTGenerator: {n_params:,} parameters (~{n_params/1e6:.1f}M)")
    return model


def load_generator(checkpoint_path: str, device: str = None) -> GPTGenerator:
    """Load generator từ checkpoint."""
    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"

    ckpt = torch.load(checkpoint_path, map_location=device)
    config = ckpt.get("config", GENERATOR_CONFIG)
    
    # Auto-adjust vocab_size from the saved state dict to prevent mismatch errors
    if "model_state_dict" in ckpt and "token_embedding.weight" in ckpt["model_state_dict"]:
        actual_vocab_size = ckpt["model_state_dict"]["token_embedding.weight"].shape[0]
        config["vocab_size"] = actual_vocab_size

    model = GPTGenerator(config)
    model.load_state_dict(ckpt["model_state_dict"])
    model.to(device)
    model.eval()

    print(f"[Generator] Loaded checkpoint: epoch={ckpt.get('epoch','?')} with vocab_size={config['vocab_size']}")
    return model
