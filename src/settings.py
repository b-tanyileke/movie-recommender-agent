"""Central application settings loaded from environment variables."""

import os

from dotenv import load_dotenv


load_dotenv()

APP_NAME = os.getenv("APP_NAME", "AI Movie Concierge")

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL1", "gemma4:e4b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_REQUEST_TIMEOUT = float(os.getenv("OLLAMA_REQUEST_TIMEOUT", "120"))

API_HOST = os.getenv("API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("API_PORT", "8000"))
API_REQUEST_TIMEOUT = float(os.getenv("API_REQUEST_TIMEOUT", "120"))
SESSION_HISTORY_TURNS = int(os.getenv("SESSION_HISTORY_TURNS", "8"))
SESSION_TTL_DAYS = int(os.getenv("SESSION_TTL_DAYS", "7"))

STREAMLIT_API_URL = os.getenv("API_URL", f"http://{API_HOST}:{API_PORT}/chat")

AWS_DEFAULT_REGION = os.getenv("AWS_DEFAULT_REGION", os.getenv("AWS_REGION", "us-east-2"))
DYNAMODB_TABLE_NAME = os.getenv("DYNAMODB_TABLE_NAME", "UserProfiles")
CHAT_SESSIONS_TABLE_NAME = os.getenv("CHAT_SESSIONS_TABLE_NAME", "ChatSessions")

TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")
TMDB_REQUEST_TIMEOUT = float(os.getenv("TMDB_REQUEST_TIMEOUT", "15"))

PHOENIX_PROJECT_NAME = os.getenv("PHOENIX_PROJECT_NAME", "movie-recommender")
PHOENIX_ENDPOINT = os.getenv("PHOENIX_ENDPOINT", "http://127.0.0.1:6006/v1/traces")
