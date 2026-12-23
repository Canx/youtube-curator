from __future__ import annotations

import re
import unicodedata
from typing import Iterable

from app.age_presets import get_age_preset
from app.models import ClassificationResult


def normalize_text(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    stripped = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", stripped).strip().lower()


def parse_iso8601_duration(duration: str) -> int:
    """Convierte duración ISO 8601 de YouTube (ej. PT1M30S) a segundos."""
    if not duration:
        return 0
    match = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", duration)
    if not match:
        return 0
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds


def classify_content(
    title: str,
    description: str,
    channel_title: str,
    rules: Iterable[dict],
    pillars: Iterable[dict] = (),
    age_group: str = "13-15",
) -> ClassificationResult:
    preset = get_age_preset(age_group)
    norm_title = normalize_text(title)
    norm_desc = normalize_text(description)
    norm_channel = normalize_text(channel_title)
    combined = f"{norm_title} {norm_desc} {norm_channel}"

    score = 0
    reasons: list[str] = []

    for rule in rules:
        pattern = normalize_text(rule["pattern"])
        if not pattern:
            continue
        matched = (
            pattern in norm_channel
            if rule["rule_type"] == "channel"
            else pattern in combined
        )
        if not matched:
            continue

        if rule["category"] == "toxic":
            score -= 3
            reason = rule.get("reason") or f"Coincide con regla tóxica '{rule['pattern']}'"
            reasons.append(f"Alerta: {reason}")
        else:
            score += 2
            reason = rule.get("reason") or f"Coincide con señal positiva '{rule['pattern']}'"
            reasons.append(f"Positivo: {reason}")

    # Señales de pilares de crecimiento personal
    for pillar in pillars:
        pillar_words = [
            w for w in normalize_text(pillar.get("query", "")).split() if len(w) >= 4
        ]
        hits = [w for w in pillar_words if w in combined]
        if hits:
            score += min(2, len(hits))
            reasons.append(f"Pilar '{pillar['name']}' ({', '.join(hits[:2])})")

    # Heurística de clickbait ajustada por edad (más estricta en 6-9 y 10-12)
    alpha_chars = [c for c in (title or "") if c.isalpha()]
    if len(alpha_chars) >= 12:
        upper_ratio = sum(1 for c in alpha_chars if c.isupper()) / len(alpha_chars)
        if upper_ratio > 0.72 and ("!" in title or "?" in title):
            score -= preset["clickbait_penalty"]
            reasons.append("Posible clickbait (mayúsculas y signos excesivos)")

    if score <= preset["toxic_threshold"]:
        label = "toxic"
    elif score >= 2:
        label = "growth"
    else:
        label = "neutral"

    return ClassificationResult(label=label, score=score, reasons=reasons)
