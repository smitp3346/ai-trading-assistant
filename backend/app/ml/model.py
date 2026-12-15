from __future__ import annotations

try:
    import torch
    import torch.nn as nn
except ImportError:  # pragma: no cover - optional dependency
    torch = None
    nn = None


if torch is not None:

    class AttentionPooling(nn.Module):
        def __init__(self, hidden_size: int):
            super().__init__()
            self.score = nn.Linear(hidden_size, 1)

        def forward(self, x):
            weights = torch.softmax(self.score(x), dim=1)
            return torch.sum(weights * x, dim=1), weights


    class GRUAttentionModel(nn.Module):
        def __init__(self, market_features: int, news_features: int, macro_features: int, hidden_size: int = 64):
            super().__init__()
            self.time_gru_1 = nn.GRU(market_features, hidden_size, batch_first=True)
            self.time_gru_2 = nn.GRU(hidden_size, hidden_size, batch_first=True)
            self.time_attention = AttentionPooling(hidden_size)

            self.news_projection = nn.Linear(news_features, hidden_size)
            self.news_attention = AttentionPooling(hidden_size)

            self.macro_branch = nn.Sequential(
                nn.Linear(macro_features, hidden_size),
                nn.ReLU(),
                nn.Dropout(0.15),
            )

            self.head = nn.Sequential(
                nn.Linear(hidden_size * 3, hidden_size),
                nn.ReLU(),
                nn.Dropout(0.2),
                nn.Linear(hidden_size, 4),
            )

        def forward(self, market_seq, news_seq, macro_vec):
            market_hidden, _ = self.time_gru_1(market_seq)
            market_hidden, _ = self.time_gru_2(market_hidden)
            market_context, _ = self.time_attention(market_hidden)

            news_hidden = torch.relu(self.news_projection(news_seq))
            news_context, _ = self.news_attention(news_hidden)

            macro_context = self.macro_branch(macro_vec)
            fused = torch.cat([market_context, news_context, macro_context], dim=-1)
            return self.head(fused)


else:

    class GRUAttentionModel:  # pragma: no cover - optional dependency
        def __init__(self, *args, **kwargs):
            raise RuntimeError("PyTorch is not installed. Install torch to use the GRU-attention model.")


def load_model(*args, **kwargs):  # pragma: no cover - optional dependency
    if torch is None:
        return None
    return GRUAttentionModel(*args, **kwargs)

