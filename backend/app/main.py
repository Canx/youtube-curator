from __future__ import annotations

import random
import sqlite3
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from googleapiclient.errors import HttpError

from app.age_presets import AGE_PRESETS, get_age_preset
from app.classifier import classify_content
from app.config import FRONTEND_URL
from app.db import Database
from app.models import (
    AddToPlaylistRequest,
    DiscoverRequest,
    PillarCreate,
    ProfileAgeUpdate,
    ProfileUpdate,
    RateVideoRequest,
    RuleCreate,
    SubscribeRequest,
)
from app.youtube_client import (
    YouTubeClient,
    YouTubeNotAuthenticatedError,
    YouTubeNotConfiguredError,
)


def create_app(db: Database | None = None, yt_client: YouTubeClient | None = None) -> FastAPI:
    app = FastAPI(title="YouTube Curator API", version="0.2.0")
    database = db or Database()
    youtube = yt_client or YouTubeClient()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[FRONTEND_URL, "http://127.0.0.1:5175", "http://localhost:5175"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def _ensure_legacy_migrated() -> None:
        if not database.list_profiles() and hasattr(youtube, "migrate_legacy_token"):
            migrated = youtube.migrate_legacy_token()
            if migrated and migrated.get("id"):
                database.upsert_profile(
                    profile_id=migrated["id"],
                    title=migrated["title"],
                    thumbnail=migrated.get("thumbnail", ""),
                    age_group="13-15",
                    activate=True,
                )

    def _require_active_profile() -> dict:
        _ensure_legacy_migrated()
        active = database.get_active_profile()
        if not active:
            raise YouTubeNotAuthenticatedError("No hay ningún perfil de YouTube conectado.")
        return active

    def _handle_yt_error(exc: Exception) -> HTTPException:
        if isinstance(exc, YouTubeNotConfiguredError):
            return HTTPException(status_code=400, detail=str(exc))
        if isinstance(exc, YouTubeNotAuthenticatedError):
            return HTTPException(status_code=401, detail=str(exc))
        if isinstance(exc, HttpError):
            return HTTPException(status_code=exc.resp.status, detail=f"Error de YouTube API: {exc}")
        return HTTPException(status_code=500, detail=str(exc))

    # --- Auth & Profiles ---
    @app.get("/api/auth/status")
    def auth_status():
        _ensure_legacy_migrated()
        configured = youtube.has_client_secret()
        profiles = database.list_profiles()
        active = database.get_active_profile()
        authenticated = bool(active and youtube.has_valid_token(active["id"]))
        active_age = active.get("age_group", "13-15") if active else "13-15"
        preset = get_age_preset(active_age)
        return {
            "configured": configured,
            "authenticated": authenticated,
            "client_secret_path": str(youtube.client_secret_path),
            "channel": active if authenticated else None,
            "profiles": profiles,
            "recommended_creators": preset.get("recommended_creators", []),
            "category_packs": preset.get("category_packs", []),
            "age_groups": [
                {"id": k, "label": v["label"]} for k, v in AGE_PRESETS.items()
            ],
        }

    @app.get("/api/auth/login-url")
    def auth_login_url():
        try:
            return {"url": youtube.create_auth_url()}
        except Exception as exc:
            raise _handle_yt_error(exc)

    @app.get("/api/auth/callback")
    def auth_callback(request: Request, state: str = "", error: str = ""):
        if error:
            return RedirectResponse(url=f"{FRONTEND_URL}/?auth_error={error}")
        try:
            channel = youtube.exchange_code(state=state, authorization_response_url=str(request.url))
            database.upsert_profile(
                profile_id=channel["id"],
                title=channel["title"],
                thumbnail=channel.get("thumbnail", ""),
                age_group="13-15",
                activate=True,
            )
            return RedirectResponse(url=f"{FRONTEND_URL}/?connected=1")
        except Exception as exc:
            return RedirectResponse(url=f"{FRONTEND_URL}/?auth_error={str(exc)[:120]}")

    @app.post("/api/auth/logout")
    def auth_logout():
        active = database.get_active_profile()
        if active:
            youtube.delete_token(active["id"])
            database.delete_profile(active["id"])
        return {"ok": True}

    @app.get("/api/profiles")
    def list_profiles():
        _ensure_legacy_migrated()
        return database.list_profiles()

    @app.post("/api/profiles/{profile_id}/activate")
    def activate_profile(profile_id: str):
        updated = database.activate_profile(profile_id)
        if not updated:
            raise HTTPException(status_code=404, detail="Perfil no encontrado.")
        return updated

    @app.patch("/api/profiles/{profile_id}")
    def update_profile(profile_id: str, payload: ProfileUpdate):
        updated = database.update_profile_settings(
            profile_id=profile_id,
            display_name=payload.display_name,
            birth_date=payload.birth_date,
            age_group=payload.age_group,
            apply_preset=payload.apply_preset,
        )
        if not updated:
            raise HTTPException(status_code=404, detail="Perfil no encontrado.")
        return updated

    @app.patch("/api/profiles/{profile_id}/age")
    def update_profile_age(profile_id: str, payload: ProfileAgeUpdate):
        updated = database.update_profile_age(
            profile_id=profile_id,
            age_group=payload.age_group,
            apply_preset=payload.apply_preset,
        )
        if not updated:
            raise HTTPException(status_code=404, detail="Perfil no encontrado.")
        return updated

    @app.delete("/api/profiles/{profile_id}")
    def delete_profile(profile_id: str):
        youtube.delete_token(profile_id)
        if not database.delete_profile(profile_id):
            raise HTTPException(status_code=404, detail="Perfil no encontrado.")
        return {"ok": True}

    # --- Pillars ---
    @app.get("/api/pillars")
    def list_pillars():
        return database.list_pillars()

    @app.post("/api/pillars", status_code=201)
    def create_pillar(payload: PillarCreate):
        try:
            return database.add_pillar(payload.name, payload.query, payload.description)
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Ya existe un pilar con ese nombre en este perfil.")

    @app.delete("/api/pillars/{pillar_id}")
    def remove_pillar(pillar_id: int):
        if not database.delete_pillar(pillar_id):
            raise HTTPException(status_code=404, detail="Pilar no encontrado.")
        return {"ok": True}

    # --- Rules ---
    @app.get("/api/rules")
    def list_rules():
        return database.list_rules()

    @app.post("/api/rules", status_code=201)
    def create_rule(payload: RuleCreate):
        try:
            return database.add_rule(
                payload.rule_type, payload.pattern, payload.category, payload.reason
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Esa regla ya existe en este perfil.")

    @app.delete("/api/rules/{rule_id}")
    def remove_rule(rule_id: int):
        if not database.delete_rule(rule_id):
            raise HTTPException(status_code=404, detail="Regla no encontrada.")
        return {"ok": True}

    # --- Audit ---
    @app.get("/api/audit")
    def audit_profile():
        try:
            active = _require_active_profile()
            subs = youtube.list_subscriptions(profile_id=active["id"], max_results=50)
            likes = youtube.list_liked_videos(profile_id=active["id"], max_results=30)
        except Exception as exc:
            raise _handle_yt_error(exc)

        age_group = active.get("age_group", "13-15")
        rules = database.list_rules(active["id"])
        pillars = database.list_pillars(active["id"])

        scored_subs = []
        for sub in subs:
            cls = classify_content(
                title=sub["title"],
                description=sub.get("description", ""),
                channel_title=sub["title"],
                rules=rules,
                pillars=pillars,
                age_group=age_group,
            )
            scored_subs.append({**sub, "classification": cls.model_dump()})

        scored_likes = []
        for vid in likes:
            cls = classify_content(
                title=vid["title"],
                description=vid.get("description", ""),
                channel_title=vid.get("channel_title", ""),
                rules=rules,
                pillars=pillars,
                age_group=age_group,
            )
            scored_likes.append({**vid, "classification": cls.model_dump()})

        def summarize(items: list[dict]) -> dict[str, int]:
            return {
                "total": len(items),
                "growth": sum(1 for i in items if i["classification"]["label"] == "growth"),
                "neutral": sum(1 for i in items if i["classification"]["label"] == "neutral"),
                "toxic": sum(1 for i in items if i["classification"]["label"] == "toxic"),
            }

        return {
            "profile": active,
            "summary": {
                "subscriptions": summarize(scored_subs),
                "liked_videos": summarize(scored_likes),
            },
            "subscriptions": scored_subs,
            "liked_videos": scored_likes,
        }

    # --- Discover & Seed ---
    @app.post("/api/discover")
    def discover_content(payload: DiscoverRequest):
        try:
            active = _require_active_profile()
            age_group = active.get("age_group", "13-15")
            preset = get_age_preset(age_group)
            effective_query = payload.query.strip()
            if preset["query_suffix"] and preset["query_suffix"] not in effective_query.lower():
                effective_query = f"{effective_query} {preset['query_suffix']}"

            videos = youtube.discover_videos(
                profile_id=active["id"],
                query=effective_query,
                fmt=payload.format,
                language=payload.language,
                max_results=payload.max_results,
            )
        except Exception as exc:
            raise _handle_yt_error(exc)

        rules = database.list_rules(active["id"])
        pillars = database.list_pillars(active["id"])

        enriched = []
        for vid in videos:
            cls = classify_content(
                title=vid["title"],
                description=vid.get("description", ""),
                channel_title=vid.get("channel_title", ""),
                rules=rules,
                pillars=pillars,
                age_group=age_group,
            )
            if cls.label != "toxic":
                enriched.append({**vid, "classification": cls.model_dump()})

        enriched.sort(
            key=lambda v: (v["classification"]["score"], v.get("like_count", 0)),
            reverse=True,
        )
        return {"items": enriched, "effective_query": effective_query, "age_group": age_group}

    @app.post("/api/discover/ideas")
    def discover_ideas(fmt: str = "all", language: str = "es"):
        """Genera un mix variado de ideas de siembra rotando creadores y pilares de la edad activa."""
        try:
            active = _require_active_profile()
            age_group = active.get("age_group", "13-15")
            preset = get_age_preset(age_group)
            creators = list(preset.get("recommended_creators", []))
            pillars = database.list_pillars(active["id"])
            rules = database.list_rules(active["id"])

            pool: list[str] = []
            if creators:
                pool.extend(random.sample(creators, k=min(2, len(creators))))
            if pillars:
                pillar_queries = [p["query"] for p in pillars]
                pool.extend(random.sample(pillar_queries, k=min(2, len(pillar_queries))))

            seen_ids: set[str] = set()
            collected: list[dict] = []
            for q in pool[:3]:
                batch = youtube.discover_videos(
                    profile_id=active["id"],
                    query=q,
                    fmt=fmt,
                    language=language,
                    max_results=5,
                )
                for vid in batch:
                    if vid["video_id"] in seen_ids:
                        continue
                    seen_ids.add(vid["video_id"])
                    cls = classify_content(
                        title=vid["title"],
                        description=vid.get("description", ""),
                        channel_title=vid.get("channel_title", ""),
                        rules=rules,
                        pillars=pillars,
                        age_group=age_group,
                    )
                    if cls.label != "toxic":
                        collected.append({**vid, "classification": cls.model_dump()})
        except Exception as exc:
            raise _handle_yt_error(exc)

        collected.sort(
            key=lambda v: (v["classification"]["score"], v.get("like_count", 0)),
            reverse=True,
        )
        return {"items": collected[:15], "age_group": age_group}

    @app.post("/api/discover/creators")
    def discover_creators(
        language: str = "es",
        pack_name: str = "",
        topic: str = "",
    ):
        """Descubre canales nuevos en YouTube alineados con la categoría elegida o el tema actual."""
        try:
            active = _require_active_profile()
            age_group = active.get("age_group", "13-15")
            preset = get_age_preset(age_group)
            pillars = database.list_pillars(active["id"])
            rules = database.list_rules(active["id"])

            existing_subs = youtube.list_subscriptions(profile_id=active["id"], max_results=50)
            sub_ids = {s["channel_id"] for s in existing_subs}

            chosen_queries: list[str] = []
            if pack_name.strip():
                matched_pack = next(
                    (
                        p
                        for p in preset.get("category_packs", [])
                        if p["name"].lower() == pack_name.strip().lower()
                    ),
                    None,
                )
                if matched_pack and matched_pack.get("queries"):
                    pq = list(matched_pack["queries"])
                    chosen_queries = random.sample(pq, k=min(2, len(pq)))

            if not chosen_queries and topic.strip():
                chosen_queries = [topic.strip()]

            if not chosen_queries:
                query_pool = [p["query"] for p in pillars] or ["divulgacion cientifica"]
                chosen_queries = random.sample(query_pool, k=min(2, len(query_pool)))

            seen_ids: set[str] = set()
            fresh_channels: list[dict] = []

            for q in chosen_queries:
                suffix = preset.get("query_suffix", "") if language == "es" else ""
                effective_q = f"{q} {suffix}".strip() if suffix and suffix not in q.lower() else q
                found = youtube.discover_channels(
                    profile_id=active["id"],
                    query=effective_q,
                    language=language,
                    max_results=6,
                )
                for ch in found:
                    cid = ch["channel_id"]
                    if cid in seen_ids or cid in sub_ids:
                        continue
                    seen_ids.add(cid)
                    cls = classify_content(
                        title=ch["title"],
                        description=ch.get("description", ""),
                        channel_title=ch["title"],
                        rules=rules,
                        pillars=pillars,
                        age_group=age_group,
                    )
                    if cls.label != "toxic":
                        fresh_channels.append({**ch, "classification": cls.model_dump()})
        except Exception as exc:
            raise _handle_yt_error(exc)

        return {"items": fresh_channels[:10], "queries": chosen_queries}

    @app.post("/api/youtube/rate")
    def rate_video(payload: RateVideoRequest):
        try:
            active = _require_active_profile()
            youtube.rate_video(active["id"], payload.video_id, payload.rating)
        except Exception as exc:
            raise _handle_yt_error(exc)
        log = database.log_action(
            action_type=f"rate:{payload.rating}",
            target_id=payload.video_id,
            target_title=payload.video_title or payload.video_id,
            details=f"Señal enviada: {payload.rating}",
            profile_id=active["id"],
        )
        return {"ok": True, "log": log}

    @app.post("/api/youtube/subscribe")
    def subscribe_channel(payload: SubscribeRequest):
        try:
            active = _require_active_profile()
            sub_id = youtube.subscribe_channel(active["id"], payload.channel_id)
        except Exception as exc:
            raise _handle_yt_error(exc)
        log = database.log_action(
            action_type="subscribe",
            target_id=payload.channel_id,
            target_title=payload.channel_title or payload.channel_id,
            details=f"subscription_id={sub_id}",
            profile_id=active["id"],
        )
        return {"ok": True, "subscription_id": sub_id, "log": log}

    @app.delete("/api/youtube/subscriptions/{subscription_id}")
    def unsubscribe_channel(subscription_id: str, title: str = ""):
        try:
            active = _require_active_profile()
            youtube.unsubscribe_channel(active["id"], subscription_id)
        except Exception as exc:
            raise _handle_yt_error(exc)
        log = database.log_action(
            action_type="unsubscribe",
            target_id=subscription_id,
            target_title=title or subscription_id,
            details="Canal eliminado de suscripciones",
            profile_id=active["id"],
        )
        return {"ok": True, "log": log}

    @app.post("/api/youtube/playlists/add")
    def add_to_playlist(payload: AddToPlaylistRequest):
        try:
            active = _require_active_profile()
            playlist = youtube.add_video_to_playlist(
                profile_id=active["id"],
                playlist_title=payload.playlist_title,
                video_id=payload.video_id,
                privacy_status=payload.privacy_status,
            )
        except Exception as exc:
            raise _handle_yt_error(exc)
        log = database.log_action(
            action_type="playlist:add",
            target_id=payload.video_id,
            target_title=payload.video_title or payload.video_id,
            details=f"Añadido a '{playlist['title']}' (https://www.youtube.com/playlist?list={playlist['id']})",
            profile_id=active["id"],
        )
        return {"ok": True, "playlist": playlist, "log": log}

    @app.get("/api/actions")
    def list_actions(limit: int = 50):
        return database.list_actions(limit=limit)

    return app


app = create_app()
