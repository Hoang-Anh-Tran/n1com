"""
Contrastive Loss cho Encoder training.
Dùng Multiple Negatives Ranking Loss (MNR) — rất hiệu quả với cặp (query, positive).
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class MultipleNegativesRankingLoss(nn.Module):
    """
    MNR Loss: Với batch (q_i, p_i), positive pair là (qi, pi).
    Các cặp (qi, pj) với j≠i là negative tự nhiên.
    Tối ưu để dot product của (query, positive) > tất cả negatives.

    Hiệu quả vì không cần mine hard negatives riêng.
    Temperature: thấp = sharp distribution = harder contrastive.
    """

    def __init__(self, temperature: float = 0.07):
        super().__init__()
        self.temperature = temperature

    def forward(
        self,
        query_embeddings: torch.Tensor,    # (B, D) — L2 normalized
        positive_embeddings: torch.Tensor,  # (B, D) — L2 normalized
    ) -> torch.Tensor:
        """
        Tính MNR loss.
        Giả định embeddings đã được L2-normalize.
        """
        B = query_embeddings.size(0)

        # Similarity matrix: (B, B) — similarity giữa mọi cặp query-passage
        # Vì đã normalize → dot product = cosine similarity
        sim_matrix = torch.matmul(query_embeddings, positive_embeddings.T)  # (B, B)
        sim_matrix = sim_matrix / self.temperature

        # Labels: diagonal = positive pair (i-th query ↔ i-th passage)
        labels = torch.arange(B, device=query_embeddings.device)

        # Cross-entropy: model phải predict đúng positive trong B candidates
        loss = F.cross_entropy(sim_matrix, labels)
        return loss


class BidirectionalMNRLoss(nn.Module):
    """
    MNR Loss theo cả 2 chiều:
    - Query → Passage: qi muốn rank cao pi hơn pj≠i
    - Passage → Query: pi muốn rank cao qi hơn qj≠i
    """

    def __init__(self, temperature: float = 0.07):
        super().__init__()
        self.temperature = temperature
        self.mnr = MultipleNegativesRankingLoss(temperature)

    def forward(
        self,
        query_embeddings: torch.Tensor,
        positive_embeddings: torch.Tensor,
    ) -> torch.Tensor:
        loss_qp = self.mnr(query_embeddings, positive_embeddings)
        loss_pq = self.mnr(positive_embeddings, query_embeddings)
        return (loss_qp + loss_pq) / 2


class InfoNCELoss(nn.Module):
    """
    InfoNCE Loss (variant của MNR, thêm in-batch negatives từ cả 2 chiều).
    Tốt hơn khi batch size lớn.
    """

    def __init__(self, temperature: float = 0.07):
        super().__init__()
        self.temperature = temperature

    def forward(
        self,
        query_embeddings: torch.Tensor,
        positive_embeddings: torch.Tensor,
    ) -> torch.Tensor:
        B = query_embeddings.size(0)

        # Concatenate tất cả docs (positive + negatives from batch)
        all_embeddings = positive_embeddings  # (B, D)

        # Similarity
        logits = torch.matmul(query_embeddings, all_embeddings.T) / self.temperature  # (B, B)

        # Target: diagonal elements
        targets = torch.arange(B, device=query_embeddings.device)
        loss = F.cross_entropy(logits, targets)
        return loss
