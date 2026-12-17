"""Compact Causal-Attention Knowledge Tracing model (Edge-KT) for ONNX INT8 export."""

import math

import torch
from torch import nn


class _CausalSelfAttention(nn.Module):
    """Lightweight causal multi-head attention using standard Linear/MatMul ops."""

    def __init__(self, d_model: int, n_heads: int) -> None:
        super().__init__()
        self.d_model = d_model
        self.n_heads = n_heads
        self.head_dim = d_model // n_heads
        self.qkv = nn.Linear(d_model, 3 * d_model)
        self.out_proj = nn.Linear(d_model, d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, seq_len, _ = x.shape
        qkv = self.qkv(x).view(batch, seq_len, 3, self.n_heads, self.head_dim)
        q, k, v = qkv.unbind(dim=2)
        q = q.transpose(1, 2)  # [B, H, L, D]
        k = k.transpose(1, 2)
        v = v.transpose(1, 2)

        scores = torch.matmul(q, k.transpose(-2, -1)) / math.sqrt(self.head_dim)
        causal = torch.triu(
            torch.ones((seq_len, seq_len), dtype=torch.bool, device=x.device),
            diagonal=1,
        )
        scores = scores.masked_fill(causal, -1e9)
        weights = torch.softmax(scores, dim=-1)
        context = torch.matmul(weights, v).transpose(1, 2).contiguous()
        return self.out_proj(context.view(batch, seq_len, self.d_model))


class EdgeDKT(nn.Module):
    """Predicts next-question correctness logits from a learner's history.

    Uses a compact 1-layer causal Transformer (SAKT-lite) over
    ``[embed(prev_concept_t), prev_difficulty_t, prev_correct_t]``, combined
    with the target question ``[embed(curr_concept_t), curr_difficulty_t]``.
    Every major weight matrix is a ``Linear`` projection, so dynamic INT8
    quantization compresses ~90%+ of parameters cleanly with zero RNN warnings.
    """

    def __init__(
        self,
        num_concepts: int,
        embed_dim: int = 24,
        hidden_dim: int = 64,
        n_heads: int = 4,
    ) -> None:
        super().__init__()
        self.num_concepts = num_concepts
        self.embed_dim = embed_dim
        self.hidden_dim = hidden_dim

        self.concept_embed = nn.Embedding(
            num_embeddings=num_concepts + 1,
            embedding_dim=embed_dim,
            padding_idx=0,
        )
        self.input_proj = nn.Linear(embed_dim + 2, hidden_dim)
        self.norm1 = nn.LayerNorm(hidden_dim)
        self.attn = _CausalSelfAttention(hidden_dim, n_heads)
        self.norm2 = nn.LayerNorm(hidden_dim)
        self.ffn = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim * 2),
            nn.ReLU(),
            nn.Linear(hidden_dim * 2, hidden_dim),
        )
        self.head = nn.Sequential(
            nn.Linear(hidden_dim + embed_dim + 1, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
        )

    def forward(
        self,
        prev_concepts: torch.Tensor,
        prev_difficulties: torch.Tensor,
        prev_correct: torch.Tensor,
        curr_concepts: torch.Tensor,
        curr_difficulties: torch.Tensor,
    ) -> torch.Tensor:
        """Return next-step correctness logits of shape ``[batch, seq_len]``."""

        prev_emb = self.concept_embed(prev_concepts)
        x = self.input_proj(
            torch.cat(
                [
                    prev_emb,
                    prev_difficulties.unsqueeze(-1),
                    prev_correct.unsqueeze(-1),
                ],
                dim=-1,
            )
        )
        x = x + self.attn(self.norm1(x))
        x = x + self.ffn(self.norm2(x))

        curr_emb = self.concept_embed(curr_concepts)
        head_in = torch.cat(
            [x, curr_emb, curr_difficulties.unsqueeze(-1)],
            dim=-1,
        )
        return self.head(head_in).squeeze(-1)

    @property
    def num_parameters(self) -> int:
        return sum(param.numel() for param in self.parameters())
