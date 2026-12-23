from app.classifier import classify_content, parse_iso8601_duration


def test_parse_iso8601_duration():
    assert parse_iso8601_duration("PT45S") == 45
    assert parse_iso8601_duration("PT1M5S") == 65
    assert parse_iso8601_duration("PT1H2M3S") == 3723
    assert parse_iso8601_duration("INVALID") == 0


def test_classify_toxic_content():
    rules = [
        {"rule_type": "keyword", "pattern": "skibidi", "category": "toxic", "reason": "Brainrot"},
        {"rule_type": "channel", "pattern": "salseo tv", "category": "toxic", "reason": "Drama"},
    ]
    res = classify_content(
        title="SKIBIDI EXTREMO NO VAS A CREER ESTO!!!",
        description="Drama total",
        channel_title="Salseo TV",
        rules=rules,
    )
    assert res.label == "toxic"
    assert res.score <= -2
    assert len(res.reasons) >= 2


def test_classify_growth_content():
    rules = [
        {"rule_type": "keyword", "pattern": "experimento", "category": "growth", "reason": "Ciencia"},
    ]
    pillars = [
        {"name": "Ciencia", "query": "fisica espacio experimentos curiosidades"},
    ]
    res = classify_content(
        title="Experimento de física cuántica explicado fácil",
        description="Curiosidades del espacio y la ciencia",
        channel_title="QuantumFracture",
        rules=rules,
        pillars=pillars,
    )
    assert res.label == "growth"
    assert res.score >= 2
    assert any("Pilar 'Ciencia'" in r for r in res.reasons)


def test_classify_stricter_for_younger_age_group():
    # Clickbait puro en mayúsculas y exclamaciones:
    # en 13-15 penaliza -1 (neutral), en 6-9 penaliza -2 con umbral -1 (toxic)
    res_teen = classify_content(
        title="INCREIBLE RETO EXTREMO EN CASA!!!",
        description="Mira esto",
        channel_title="Canal Variado",
        rules=[],
        age_group="13-15",
    )
    res_kid = classify_content(
        title="INCREIBLE RETO EXTREMO EN CASA!!!",
        description="Mira esto",
        channel_title="Canal Variado",
        rules=[],
        age_group="6-9",
    )
    assert res_teen.label == "neutral"
    assert res_kid.label == "toxic"
