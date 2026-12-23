from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("YT_CURATOR_DATA_DIR", str(BASE_DIR / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)

CLIENT_SECRET_PATH = Path(
    os.getenv("YT_CLIENT_SECRET_PATH", str(BASE_DIR / "client_secret.json"))
)
TOKEN_PATH = Path(os.getenv("YT_TOKEN_PATH", str(DATA_DIR / "token.json")))
TOKENS_DIR = Path(os.getenv("YT_TOKENS_DIR", str(DATA_DIR / "tokens")))
TOKENS_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = Path(os.getenv("YT_DB_PATH", str(DATA_DIR / "curator.sqlite3")))

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8010")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5175")
OAUTH_REDIRECT_URI = f"{BACKEND_URL}/api/auth/callback"

YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.force-ssl",
]
