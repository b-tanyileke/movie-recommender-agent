"""Memory package settings shim."""

from src import settings as src_settings

AWS_DEFAULT_REGION = src_settings.AWS_DEFAULT_REGION
DYNAMODB_TABLE_NAME = src_settings.DYNAMODB_TABLE_NAME
CHAT_SESSIONS_TABLE_NAME = src_settings.CHAT_SESSIONS_TABLE_NAME
SESSION_TTL_DAYS = src_settings.SESSION_TTL_DAYS
