from pathlib import Path
from fastapi.testclient import TestClient

from app.db import Database
from app.main import create_app


class FakeYouTubeClient:
    def __init__(self) -> None:
        self.client_secret_path = Path("/fake/client_secret.json")
        self.rated: list[tuple[str, str, str]] = []
        self.subscribed: list[tuple[str, str]] = []
        self.unsubscribed: list[tuple[str, str]] = []
        self.playlist_adds: list[tuple[str, str, str]] = []
        self.last_discover_query: str = ""
        self.deleted_tokens: list[str] = []

    def has_client_secret(self) -> bool:
        return True

    def has_valid_token(self, profile_id: str) -> bool:
        return True

    def migrate_legacy_token(self):
        return None

    def delete_token(self, profile_id: str):
        self.deleted_tokens.append(profile_id)

    def create_auth_url(self):
        return "https://accounts.google.com/o/oauth2/auth?fake=1"

    def list_subscriptions(self, profile_id: str, max_results: int = 50):
        return [
            {
                "subscription_id": "sub_1",
                "channel_id": "UC_SCI",
                "title": "Divulgación Ciencia",
                "description": "Experimentos de fisica y espacio",
                "thumbnail": "",
            },
            {
                "subscription_id": "sub_2",
                "channel_id": "UC_TOX",
                "title": "Skibidi Salseo Diario",
                "description": "Peleas y broma pesada",
                "thumbnail": "",
            },
        ]

    def list_liked_videos(self, profile_id: str, max_results: int = 30):
        return [
            {
                "video_id": "vid_good",
                "title": "Cómo funciona un cohete espacial - Experimento",
                "description": "Divulgacion cientifica",
                "channel_id": "UC_SCI",
                "channel_title": "Divulgación Ciencia",
                "published_at": "2026-01-01T00:00:00Z",
                "thumbnail": "",
                "duration_seconds": 620,
                "is_short": False,
                "view_count": 100000,
                "like_count": 9000,
            }
        ]

    def discover_videos(
        self, profile_id: str, query: str, fmt: str = "all", language: str = "es", max_results: int = 12
    ):
        self.last_discover_query = query
        return [
            {
                "video_id": "vid_ok",
                "title": "Experimento de robótica y programación en 60 segundos",
                "description": "Tutorial rapido",
                "channel_id": "UC_TECH",
                "channel_title": "MakerLab",
                "published_at": "2026-01-02T00:00:00Z",
                "thumbnail": "",
                "duration_seconds": 55,
                "is_short": True,
                "view_count": 50000,
                "like_count": 4200,
            },
            {
                "video_id": "vid_bad",
                "title": "Skibidi brainrot broma pesada",
                "description": "Salseo",
                "channel_id": "UC_BAD",
                "channel_title": "Canal Basura",
                "published_at": "2026-01-02T00:00:00Z",
                "thumbnail": "",
                "duration_seconds": 40,
                "is_short": True,
                "view_count": 999999,
                "like_count": 1000,
            },
        ]

    def discover_channels(
        self, profile_id: str, query: str, language: str = "es", max_results: int = 8
    ):
        return [
            {
                "channel_id": "UC_NEW_1",
                "title": "Ciencia Nueva",
                "description": "Experimentos y divulgacion",
                "thumbnail": "",
            },
            {
                "channel_id": "UC_SCI",
                "title": "Divulgación Ciencia",
                "description": "Ya suscrito",
                "thumbnail": "",
            },
        ]

    def rate_video(self, profile_id: str, video_id: str, rating: str):
        self.rated.append((profile_id, video_id, rating))

    def subscribe_channel(self, profile_id: str, channel_id: str) -> str:
        self.subscribed.append((profile_id, channel_id))
        return f"sub_{channel_id}"

    def unsubscribe_channel(self, profile_id: str, subscription_id: str):
        self.unsubscribed.append((profile_id, subscription_id))

    def add_video_to_playlist(
        self, profile_id: str, playlist_title: str, video_id: str, privacy_status: str = "unlisted"
    ):
        self.playlist_adds.append((profile_id, playlist_title, video_id))
        return {"id": "PL_123", "title": playlist_title}


def _make_client(tmp_path: Path):
    db = Database(db_path=tmp_path / "test.sqlite3")
    db.upsert_profile("UC_TEEN", "Perfil TV", "", age_group="13-15", activate=True)
    fake_yt = FakeYouTubeClient()
    app = create_app(db=db, yt_client=fake_yt)
    return TestClient(app), fake_yt, db


def test_multi_profile_and_age_presets(tmp_path: Path):
    client, fake_yt, db = _make_client(tmp_path)
    db.upsert_profile("UC_KID", "Peque TV", "", age_group="6-9", activate=False)

    status = client.get("/api/auth/status").json()
    assert status["authenticated"] is True
    assert status["channel"]["id"] == "UC_TEEN"
    assert len(status["profiles"]) == 2
    assert len(status["age_groups"]) == 4

    # Cambiar a perfil infantil
    res = client.post("/api/profiles/UC_KID/activate")
    assert res.status_code == 200
    assert res.json()["age_group"] == "6-9"

    # Los pilares ahora deben ser los de 6-9
    kid_pillars = client.get("/api/pillars").json()
    assert any("Dinosaurios" in p["name"] for p in kid_pillars)

    # Descubrir en 6-9 añade sufijo infantil automáticamente
    disc = client.post("/api/discover", json={"query": "planetas", "format": "all"})
    assert disc.status_code == 200
    assert "para niños" in fake_yt.last_discover_query

    # Ideas automáticas por edad
    ideas = client.post("/api/discover/ideas?fmt=all")
    assert ideas.status_code == 200
    assert len(ideas.json()["items"]) >= 1

    # Descubrir creadores nuevos alineados con una categoría concreta (excluye UC_SCI ya suscrito)
    creators_res = client.post("/api/discover/creators?pack_name=Ciencia%20y%20Mundo")
    assert creators_res.status_code == 200
    body = creators_res.json()
    ids = [c["channel_id"] for c in body["items"]]
    assert "UC_NEW_1" in ids
    assert "UC_SCI" not in ids
    assert any("niños" in q or "fabrica" in q or "animales" in q or "dinosaurios" in q for q in body["queries"])

    # Cambiar edad del perfil con apply_preset=True reemplaza pilares
    upd = client.patch(
        "/api/profiles/UC_KID/age",
        json={"age_group": "16+", "apply_preset": True},
    )
    assert upd.status_code == 200
    assert upd.json()["age_group"] == "16+"
    older_pillars = client.get("/api/pillars").json()
    assert any("Finanzas" in p["name"] for p in older_pillars)

    # Configurar nombre y fecha de nacimiento (8 años en 2026 -> 2018-05-10 -> franja 6-9)
    upd_full = client.patch(
        "/api/profiles/UC_KID",
        json={"display_name": "Mateo", "birth_date": "2018-05-10", "apply_preset": True},
    )
    assert upd_full.status_code == 200
    prof = upd_full.json()
    assert prof["display_name"] == "Mateo"
    assert prof["effective_name"] == "Mateo"
    assert prof["birth_date"] == "2018-05-10"
    assert prof["age_years"] == 8
    assert prof["age_group"] == "6-9"


def test_pillars_and_rules_crud(tmp_path: Path):
    client, _, _ = _make_client(tmp_path)

    res = client.get("/api/pillars")
    assert res.status_code == 200
    assert len(res.json()) >= 5

    created = client.post(
        "/api/pillars",
        json={"name": "Ajedrez", "query": "ajedrez estrategia aperturas", "description": "Táctica"},
    )
    assert created.status_code == 201
    pillar_id = created.json()["id"]

    assert client.delete(f"/api/pillars/{pillar_id}").status_code == 200

    rule = client.post(
        "/api/rules",
        json={"rule_type": "channel", "pattern": "canal toxico", "category": "toxic", "reason": "Evitar"},
    )
    assert rule.status_code == 201
    assert client.delete(f"/api/rules/{rule.json()['id']}").status_code == 200


def test_audit_and_seeding_actions_are_logged(tmp_path: Path):
    client, fake_yt, _ = _make_client(tmp_path)

    audit = client.get("/api/audit")
    assert audit.status_code == 200
    data = audit.json()
    assert data["summary"]["subscriptions"]["growth"] == 1
    assert data["summary"]["subscriptions"]["toxic"] == 1
    assert data["summary"]["liked_videos"]["growth"] == 1

    assert (
        client.post(
            "/api/youtube/rate",
            json={"video_id": "vid_ok", "video_title": "Robótica", "rating": "like"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/youtube/subscribe",
            json={"channel_id": "UC_TECH", "channel_title": "MakerLab"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/youtube/playlists/add",
            json={"playlist_title": "Shorts con Propósito", "video_id": "vid_ok", "video_title": "Robótica"},
        ).status_code
        == 200
    )
    assert client.delete("/api/youtube/subscriptions/sub_2?title=Skibidi").status_code == 200

    assert fake_yt.rated == [("UC_TEEN", "vid_ok", "like")]
    assert fake_yt.subscribed == [("UC_TEEN", "UC_TECH")]
    assert fake_yt.unsubscribed == [("UC_TEEN", "sub_2")]
    assert fake_yt.playlist_adds == [("UC_TEEN", "Shorts con Propósito", "vid_ok")]
    assert len(client.get("/api/actions").json()) == 4
