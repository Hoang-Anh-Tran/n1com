"""
3 Custom PyTorch Models for User Behavior Prediction & Classification.

Models:
  1. BehaviorRNN    — Vanilla RNN
  2. BehaviorLSTM   — Standard LSTM
  3. BehaviorBiLSTM — Bidirectional LSTM

Task: Given sequence of (action, product) pairs → predict next action.
All 3 share identical embedding + classifier for FAIR comparison.
Only the recurrent layer differs.
"""
import torch
import torch.nn as nn


class BehaviorRNN(nn.Module):
    """Vanilla RNN for user behavior sequence prediction."""

    def __init__(self, num_actions=9, num_products=50,
                 embed_dim=32, hidden_dim=64, num_layers=2, dropout=0.3):
        super().__init__()
        self.model_name = "RNN"

        self.action_emb = nn.Embedding(num_actions, embed_dim, padding_idx=0)
        self.product_emb = nn.Embedding(num_products, embed_dim, padding_idx=0)

        self.rnn = nn.RNN(
            input_size=embed_dim * 2,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
            nonlinearity="tanh",
        )

        self.classifier = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout * 0.5),
            nn.Linear(hidden_dim // 2, num_actions - 1),  # exclude PAD
        )

    def forward(self, action_ids, product_ids):
        x = torch.cat([self.action_emb(action_ids),
                        self.product_emb(product_ids)], dim=-1)
        out, _ = self.rnn(x)
        return self.classifier(out[:, -1])


class BehaviorLSTM(nn.Module):
    """Standard LSTM for user behavior sequence prediction."""

    def __init__(self, num_actions=9, num_products=50,
                 embed_dim=32, hidden_dim=64, num_layers=2, dropout=0.3):
        super().__init__()
        self.model_name = "LSTM"

        self.action_emb = nn.Embedding(num_actions, embed_dim, padding_idx=0)
        self.product_emb = nn.Embedding(num_products, embed_dim, padding_idx=0)

        self.lstm = nn.LSTM(
            input_size=embed_dim * 2,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
        )

        self.classifier = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout * 0.5),
            nn.Linear(hidden_dim // 2, num_actions - 1),
        )

    def forward(self, action_ids, product_ids):
        x = torch.cat([self.action_emb(action_ids),
                        self.product_emb(product_ids)], dim=-1)
        out, _ = self.lstm(x)
        return self.classifier(out[:, -1])


class BehaviorBiLSTM(nn.Module):
    """Bidirectional LSTM for user behavior sequence prediction."""

    def __init__(self, num_actions=9, num_products=50,
                 embed_dim=32, hidden_dim=64, num_layers=2, dropout=0.3):
        super().__init__()
        self.model_name = "BiLSTM"

        self.action_emb = nn.Embedding(num_actions, embed_dim, padding_idx=0)
        self.product_emb = nn.Embedding(num_products, embed_dim, padding_idx=0)

        self.bilstm = nn.LSTM(
            input_size=embed_dim * 2,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=True,
        )

        self.classifier = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout * 0.5),
            nn.Linear(hidden_dim, num_actions - 1),
        )

    def forward(self, action_ids, product_ids):
        x = torch.cat([self.action_emb(action_ids),
                        self.product_emb(product_ids)], dim=-1)
        out, _ = self.bilstm(x)
        return self.classifier(out[:, -1])
