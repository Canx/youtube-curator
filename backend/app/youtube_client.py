from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.classifier import parse_iso8601_duration
from app.config import (
    CLIENT_SECRET_PATH,
    OAUTH_REDIRECT_URI,
    TOKEN_PATH,
    TOKENS_DIR,
    YOUTUBE_SCOPES,
)

# Necesario para desarrollo local en http://localhost
os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")


class YouTubeNotConfiguredError(RuntimeError):
    pass


class YouTubeNotAuthenticatedError(RuntimeError):
    pass


def _safe_filename(profile_id: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "_", profile_id)


class YouTubeClient:
    def __init__(
        self,
        client_secret_path: Path = CLIENT_SECRET_PATH,
        token_path: Path = TOKEN_PATH,
        tokens_dir: Path = TOKENS_DIR,
        redirect_uri: str = OAUTH_REDIRECT_URI,
    ) -> None:
        self.client_secret_path = client_secret_path
        self.token_path = token_path
        self.tokens_dir = tokens_dir
        self.tokens_dir.mkdir(parents=True, exist_ok=True)
        self.redirect_uri = redirect_uri
        self._pending_flows: dict[str, Flow] = {}

    def has_client_secret(self) -> bool:
        return self.client_secret_path.exists()

    def _profile_token_path(self, profile_id: str) -> Path:
        return self.tokens_dir / f"{_safe_filename(profile_id)}.json"

    def _load_credentials_from_path(self, path: Path) -> Credentials | None:
        if not path.exists():
            return None
        creds = Credentials.from_authorized_user_file(str(path), YOUTUBE_SCOPES)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            self._save_credentials_to_path(creds, path)
        return creds if creds and creds.valid else None

    def _save_credentials_to_path(self, creds: Credentials, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(creds.to_json(), encoding="utf-8")

    def migrate_legacy_token(self) -> dict[str, Any] | None:
        """Si existe token.json de la versión anterior, lo mueve a tokens/<channel_id>.json."""
        if not self.token_path.exists():
            return None
        creds = self._load_credentials_from_path(self.token_path)
        if not creds:
            return None
        try:
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            channel = self._fetch_my_channel(yt)
            if channel.get("id"):
                self._save_credentials_to_path(creds, self._profile_token_path(channel["id"]))
                self.token_path.unlink(missing_ok=True)
                return channel
        except HttpError:
            return None
        return None

    def delete_token(self, profile_id: str) -> None:
        self._profile_token_path(profile_id).unlink(missing_ok=True)

    def create_auth_url(self) -> str:
        if not self.has_client_secret():
            raise YouTubeNotConfiguredError(
                f"No se encontró client_secret.json en {self.client_secret_path}"
            )
        flow = Flow.from_client_secrets_file(
            str(self.client_secret_path),
            scopes=YOUTUBE_SCOPES,
            redirect_uri=self.redirect_uri,
        )
        auth_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="select_account consent",
        )
        self._pending_flows[state] = flow
        return auth_url

    def exchange_code(self, state: str, authorization_response_url: str) -> dict[str, Any]:
        flow = self._pending_flows.pop(state, None)
        if flow is None:
            if not self.has_client_secret():
                raise YouTubeNotConfiguredError("Falta client_secret.json")
            flow = Flow.from_client_secrets_file(
                str(self.client_secret_path),
                scopes=YOUTUBE_SCOPES,
                redirect_uri=self.redirect_uri,
                state=state,
            )
        flow.fetch_token(authorization_response=authorization_response_url)
        creds = flow.credentials
        yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
        channel = self._fetch_my_channel(yt)
        if not channel.get("id"):
            raise RuntimeError("El perfil elegido no tiene un canal de YouTube inicializado.")
        self._save_credentials_to_path(creds, self._profile_token_path(channel["id"]))
        return channel

    def _service(self, profile_id: str | None = None):
        if not profile_id:
            raise YouTubeNotAuthenticatedError("No hay ningún perfil conectado.")
        creds = self._load_credentials_from_path(self._profile_token_path(profile_id))
        if not creds:
            raise YouTubeNotAuthenticatedError("La sesión de este perfil ha caducado o no existe.")
        return build("youtube", "v3", credentials=creds, cache_discovery=False)

    def _fetch_my_channel(self, yt) -> dict[str, Any]:
        resp = yt.channels().list(part="snippet,statistics", mine=True).execute()
        items = resp.get("items", [])
        if not items:
            return {"id": "", "title": "Canal sin inicializar", "thumbnail": ""}
        item = items[0]
        snippet = item.get("snippet", {})
        return {
            "id": item["id"],
            "title": snippet.get("title", "Sin nombre"),
            "description": snippet.get("description", ""),
            "thumbnail": snippet.get("thumbnails", {}).get("default", {}).get("url", ""),
        }

    def get_my_channel(self, profile_id: str) -> dict[str, Any]:
        yt = self._service(profile_id)
        return self._fetch_my_channel(yt)

    def has_valid_token(self, profile_id: str) -> bool:
        try:
            creds = self._load_credentials_from_path(self._profile_token_path(profile_id))
            return creds is not None
        except Exception:
            return False

    def list_subscriptions(self, profile_id: str, max_results: int = 50) -> list[dict[str, Any]]:
        yt = self._service(profile_id)
        resp = (
            yt.subscriptions()
            .list(part="snippet", mine=True, maxResults=min(max_results, 50), order="relevance")
            .execute()
        )
        results = []
        for item in resp.get("items", []):
            snippet = item.get("snippet", {})
            resource = snippet.get("resourceId", {})
            results.append(
                {
                    "subscription_id": item["id"],
                    "channel_id": resource.get("channelId", ""),
                    "title": snippet.get("title", ""),
                    "description": snippet.get("description", ""),
                    "thumbnail": snippet.get("thumbnails", {}).get("default", {}).get("url", ""),
                }
            )
        return results

    def list_liked_videos(self, profile_id: str, max_results: int = 30) -> list[dict[str, Any]]:
        yt = self._service(profile_id)
        resp = (
            yt.videos()
            .list(part="snippet,contentDetails,statistics", myRating="like", maxResults=min(max_results, 50))
            .execute()
        )
        return self._format_video_items(resp.get("items", []))

    def discover_videos(
        self,
        profile_id: str,
        query: str,
        fmt: str = "all",
        language: str = "es",
        max_results: int = 12,
    ) -> list[dict[str, Any]]:
        yt = self._service(profile_id)
        effective_q = query.strip()
        if fmt == "shorts" and "#shorts" not in effective_q.lower():
            effective_q = f"{effective_q} #shorts"

        search_kwargs: dict[str, Any] = {
            "part": "snippet",
            "q": effective_q,
            "type": "video",
            "maxResults": 35 if fmt == "shorts" else min(max_results * 2, 30),
            "relevanceLanguage": language,
            "safeSearch": "strict",
            "order": "relevance",
        }
        if fmt == "shorts":
            search_kwargs["videoDuration"] = "short"
        elif fmt == "long":
            search_kwargs["videoDuration"] = "medium"

        search_resp = yt.search().list(**search_kwargs).execute()
        video_ids = [
            item["id"]["videoId"]
            for item in search_resp.get("items", [])
            if item.get("id", {}).get("videoId")
        ]
        if not video_ids:
            return []

        details_resp = (
            yt.videos()
            .list(part="snippet,contentDetails,statistics", id=",".join(video_ids))
            .execute()
        )
        videos = self._format_video_items(details_resp.get("items", []))

        if fmt == "shorts":
            videos = [v for v in videos if 0 < v["duration_seconds"] <= 95]
        elif fmt == "long":
            videos = [v for v in videos if v["duration_seconds"] >= 180]

        return videos[:max_results]

    def discover_channels(
        self,
        profile_id: str,
        query: str,
        language: str = "es",
        max_results: int = 8,
    ) -> list[dict[str, Any]]:
        yt = self._service(profile_id)
        resp = (
            yt.search()
            .list(
                part="snippet",
                q=query,
                type="channel",
                maxResults=min(max_results, 15),
                relevanceLanguage=language,
                safeSearch="strict",
                order="relevance",
            )
            .execute()
        )
        channels = []
        for item in resp.get("items", []):
            snippet = item.get("snippet", {})
            channel_id = item.get("id", {}).get("channelId", "")
            if not channel_id:
                continue
            channels.append(
                {
                    "channel_id": channel_id,
                    "title": snippet.get("title", ""),
                    "description": snippet.get("description", ""),
                    "thumbnail": snippet.get("thumbnails", {}).get("default", {}).get("url", ""),
                }
            )
        return channels

    def _format_video_items(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        formatted = []
        for item in items:
            snippet = item.get("snippet", {})
            details = item.get("contentDetails", {})
            stats = item.get("statistics", {})
            duration_sec = parse_iso8601_duration(details.get("duration", ""))
            formatted.append(
                {
                    "video_id": item["id"],
                    "title": snippet.get("title", ""),
                    "description": snippet.get("description", "")[:400],
                    "channel_id": snippet.get("channelId", ""),
                    "channel_title": snippet.get("channelTitle", ""),
                    "published_at": snippet.get("publishedAt", ""),
                    "thumbnail": snippet.get("thumbnails", {}).get("medium", {}).get("url")
                    or snippet.get("thumbnails", {}).get("default", {}).get("url", ""),
                    "duration_seconds": duration_sec,
                    "is_short": 0 < duration_sec <= 65,
                    "view_count": int(stats.get("viewCount", 0) or 0),
                    "like_count": int(stats.get("likeCount", 0) or 0),
                }
            )
        return formatted

    def rate_video(self, profile_id: str, video_id: str, rating: str) -> None:
        yt = self._service(profile_id)
        yt.videos().rate(id=video_id, rating=rating).execute()

    def subscribe_channel(self, profile_id: str, channel_id: str) -> str:
        yt = self._service(profile_id)
        resp = (
            yt.subscriptions()
            .insert(
                part="snippet",
                body={
                    "snippet": {
                        "resourceId": {
                            "kind": "youtube#channel",
                            "channelId": channel_id,
                        }
                    }
                },
            )
            .execute()
        )
        return resp["id"]

    def unsubscribe_channel(self, profile_id: str, subscription_id: str) -> None:
        yt = self._service(profile_id)
        yt.subscriptions().delete(id=subscription_id).execute()

    def get_or_create_playlist(
        self, profile_id: str, title: str, privacy_status: str = "unlisted"
    ) -> dict[str, str]:
        yt = self._service(profile_id)
        resp = yt.playlists().list(part="snippet,status", mine=True, maxResults=50).execute()
        for item in resp.get("items", []):
            if item.get("snippet", {}).get("title", "").strip().lower() == title.strip().lower():
                return {"id": item["id"], "title": item["snippet"]["title"]}

        created = (
            yt.playlists()
            .insert(
                part="snippet,status",
                body={
                    "snippet": {
                        "title": title.strip(),
                        "description": "Lista curada automáticamente por YouTube Curator.",
                    },
                    "status": {"privacyStatus": privacy_status},
                },
            )
            .execute()
        )
        return {"id": created["id"], "title": created["snippet"]["title"]}

    def add_video_to_playlist(
        self,
        profile_id: str,
        playlist_title: str,
        video_id: str,
        privacy_status: str = "unlisted",
    ) -> dict[str, str]:
        playlist = self.get_or_create_playlist(
            profile_id, playlist_title, privacy_status=privacy_status
        )
        yt = self._service(profile_id)
        yt.playlistItems().insert(
            part="snippet",
            body={
                "snippet": {
                    "playlistId": playlist["id"],
                    "resourceId": {"kind": "youtube#video", "videoId": video_id},
                }
            },
        ).execute()
        return playlist
