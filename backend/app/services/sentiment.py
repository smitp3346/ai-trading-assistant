from __future__ import annotations

from functools import lru_cache
from typing import Iterable

try:
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
except Exception:  # pragma: no cover - optional ML fallback
    torch = None
    AutoModelForSequenceClassification = None
    AutoTokenizer = None

from app.core.config import settings


class FinBERTSentimentAnalyzer:
    """Lazy-loaded FinBERT scorer with a safe lexical fallback.

    The model is loaded once per process and reused for the lifetime of the app.
    """

    def __init__(self) -> None:
        self.model_name = settings.finbert_model or "ProsusAI/finbert"
        self._tokenizer = None
        self._model = None
        self._device = "cpu"

    def _ensure_loaded(self) -> bool:
        if torch is None or AutoTokenizer is None or AutoModelForSequenceClassification is None:
            return False
        if self._model is not None and self._tokenizer is not None:
            return True

        self._device = "cuda" if torch.cuda.is_available() else "cpu"
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self._model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
        self._model.to(self._device)
        self._model.eval()
        return True

    def _label_index(self, labels: dict[int, str], target: str) -> int | None:
        target = target.lower()
        for idx, label in labels.items():
            if label.lower() == target:
                return int(idx)
        return None

    def _fallback_score(self, text: str) -> float:
        positive_words = {
            "bullish",
            "beats",
            "gains",
            "up",
            "higher",
            "surge",
            "rally",
            "positive",
            "strong",
            "growth",
            "optimism",
        }
        negative_words = {
            "bearish",
            "falls",
            "drop",
            "lower",
            "slump",
            "selloff",
            "negative",
            "weak",
            "concern",
            "fear",
            "loss",
        }
        tokens = [token for token in text.lower().split() if token.isalpha() or token.isalnum()]
        if not tokens:
            return 0.0
        pos = sum(1 for token in tokens if token in positive_words)
        neg = sum(1 for token in tokens if token in negative_words)
        score = (pos - neg) / max(3, len(tokens) / 3)
        return float(max(-1.0, min(1.0, score)))

    def score_texts(self, texts: Iterable[str]) -> list[float]:
        text_list = [text.strip() for text in texts if text and text.strip()]
        if not text_list:
            return []

        if not self._ensure_loaded():
            return [round(self._fallback_score(text), 6) for text in text_list]

        assert torch is not None
        assert self._tokenizer is not None and self._model is not None

        label_map = {int(idx): str(label) for idx, label in self._model.config.id2label.items()}
        positive_index = self._label_index(label_map, "positive")
        negative_index = self._label_index(label_map, "negative")
        neutral_index = self._label_index(label_map, "neutral")

        scores: list[float] = []
        batch_size = 8

        with torch.inference_mode():
            for start in range(0, len(text_list), batch_size):
                batch = text_list[start : start + batch_size]
                encoded = self._tokenizer(
                    batch,
                    truncation=True,
                    padding=True,
                    max_length=256,
                    return_tensors="pt",
                )
                encoded = {key: value.to(self._device) for key, value in encoded.items()}
                logits = self._model(**encoded).logits
                probs = torch.softmax(logits, dim=-1).detach().cpu().numpy()
                for row in probs:
                    positive = float(row[positive_index]) if positive_index is not None else float(max(row))
                    negative = float(row[negative_index]) if negative_index is not None else 0.0
                    neutral = float(row[neutral_index]) if neutral_index is not None else 0.0
                    score = (positive - negative) * (1.0 - 0.35 * neutral)
                    scores.append(float(max(-1.0, min(1.0, score))))

        return [round(score, 6) for score in scores]


@lru_cache(maxsize=1)
def get_sentiment_analyzer() -> FinBERTSentimentAnalyzer:
    return FinBERTSentimentAnalyzer()
