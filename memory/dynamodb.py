"""Access DynamoDB to create and get user profiles."""

from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
import json
import re
from typing import Any

import boto3
from botocore.exceptions import ClientError
from llama_index.core.tools import FunctionTool

from memory.settings import (
    AWS_DEFAULT_REGION,
    CHAT_SESSIONS_TABLE_NAME,
    DYNAMODB_TABLE_NAME,
    SESSION_TTL_DAYS,
)

DEFAULT_CHAT_HISTORY_TURNS = 8
PROFILE_PREFERENCES_ATTRIBUTE = "preferences"
PROFILE_WATCH_HISTORY_ATTRIBUTE = "watch_history"
PROFILE_PREFERENCES_FALLBACK_ATTRIBUTE = "preferences"
PROFILE_WATCH_HISTORY_FALLBACK_ATTRIBUTE = "watch_history"
CHAT_HISTORY_ATTRIBUTE = "turns"
CHAT_HISTORY_UPDATED_AT_ATTRIBUTE = "updated_at"
CHAT_HISTORY_EXPIRES_AT_ATTRIBUTE = "expires_at"


@dataclass(slots=True)
class UserProfile:
    user_id: str
    preferences: list[str] = field(default_factory=list)
    watch_history: list[str] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not self.preferences and not self.watch_history


session = boto3.Session(region_name=AWS_DEFAULT_REGION)
dynamodb: Any = session.resource("dynamodb")
TABLE_NAME = DYNAMODB_TABLE_NAME


def create_user_profile(user_id: str):
    """Creates a blank profile for a new user."""
    table = dynamodb.Table(TABLE_NAME)
    try:
        table.put_item(
            Item={
                "user_id": user_id,
                PROFILE_PREFERENCES_ATTRIBUTE: [],
                PROFILE_WATCH_HISTORY_ATTRIBUTE: [],
            }
        )
        print(f"[System] Created new profile for {user_id}")
    except ClientError as e:
        print(f"Failed to create profile: {e.response['Error']['Message']}")


def get_user_profile_context(user_id: str) -> str:
    """Retrieves and formats a user's profile from DynamoDB for the LLM."""
    table = dynamodb.Table(TABLE_NAME)

    try:
        response = table.get_item(Key={"user_id": user_id})
        item = response.get("Item")

        if not item:
            create_user_profile(user_id)
            return (
                f"Context: This is a brand new user named {user_id}. "
                "Profile is completely EMPTY. Introduce yourself and ask for their favorite genres."
            )

        profile = UserProfile(
            user_id=user_id,
            preferences=_normalize_preferences(
                item.get(PROFILE_PREFERENCES_ATTRIBUTE, item.get(PROFILE_PREFERENCES_FALLBACK_ATTRIBUTE))
            ),
            watch_history=item.get(
                PROFILE_WATCH_HISTORY_ATTRIBUTE,
                item.get(PROFILE_WATCH_HISTORY_FALLBACK_ATTRIBUTE, []),
            ),
        )

        if profile.is_empty:
            return (
                f"Context: Returning User named {user_id}, but their Profile is EMPTY "
                "(No preferences or history recorded yet). Treat them like a new user and ask what genres they like."
            )

        profile_text = (
            f"Context: Returning User named {user_id} with an EXISTING PROFILE.\n"
            f"Explicit Preferences: {_format_preferences_for_context(profile.preferences)}\n"
            "Watch History:\n"
        )

        if profile.watch_history:
            profile_text += "\n".join([f"- {movie}" for movie in profile.watch_history])
        else:
            profile_text += "- No movies recorded yet."

        return profile_text

    except ClientError as e:
        print(f"DynamoDB Error: {e.response['Error']['Message']}")
        return "Context: Error retrieving user profile."


def get_recent_chat_history(user_id: str, max_turns: int = DEFAULT_CHAT_HISTORY_TURNS) -> list[dict[str, str]]:
    """Fetches the most recent chat turns saved for a user."""
    table = dynamodb.Table(CHAT_SESSIONS_TABLE_NAME)

    try:
        response = table.get_item(Key={"user_id": user_id})
        item = response.get("Item", {})
        history = item.get(CHAT_HISTORY_ATTRIBUTE, [])
        if not isinstance(history, list):
            return []
        return history[-max(1, max_turns) :]
    except ClientError as e:
        print(f"DynamoDB Error loading chat history: {e.response['Error']['Message']}")
        return []


def save_chat_history(user_id: str, turns: list[dict[str, str]], max_turns: int = DEFAULT_CHAT_HISTORY_TURNS) -> None:
    """Persists a bounded list of recent chat turns for a user."""
    table = dynamodb.Table(CHAT_SESSIONS_TABLE_NAME)
    trimmed_turns = turns[-max(1, max_turns) :]
    expires_at = int((datetime.now(timezone.utc) + timedelta(days=SESSION_TTL_DAYS)).timestamp())

    try:
        table.put_item(
            Item={
                "user_id": user_id,
                CHAT_HISTORY_ATTRIBUTE: trimmed_turns,
                CHAT_HISTORY_UPDATED_AT_ATTRIBUTE: datetime.now(timezone.utc).isoformat(),
                CHAT_HISTORY_EXPIRES_AT_ATTRIBUTE: expires_at,
            }
        )
    except ClientError as e:
        print(f"DynamoDB Error saving chat history: {e.response['Error']['Message']}")


def append_chat_turn(
    user_id: str,
    user_message: str,
    assistant_message: str,
    max_turns: int = DEFAULT_CHAT_HISTORY_TURNS,
) -> list[dict[str, str]]:
    """Appends a turn to the stored chat history and returns the updated turns."""
    turns = get_recent_chat_history(user_id, max_turns=max_turns)
    turns.append(
        {
            "user": user_message,
            "assistant": assistant_message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
    save_chat_history(user_id, turns, max_turns=max_turns)
    return turns


def update_user_preferences(user_id: str, new_preferences: str) -> str:
    """
    Merges new preference notes into the stored preferences list.
    Existing entries are preserved and deduplicated.
    """
    table = dynamodb.Table(TABLE_NAME)
    try:
        current_item = table.get_item(Key={"user_id": user_id}).get("Item", {})
        existing_preferences = _normalize_preferences(
            current_item.get(PROFILE_PREFERENCES_ATTRIBUTE, current_item.get(PROFILE_PREFERENCES_FALLBACK_ATTRIBUTE))
        )
        incoming_preferences = _parse_incoming_preferences(new_preferences)

        if not incoming_preferences:
            return f"No new preferences detected for {user_id}."

        merged_preferences = _merge_unique_preferences(existing_preferences, incoming_preferences)

        table.update_item(
            Key={"user_id": user_id},
            UpdateExpression="SET preferences = :p",
            ExpressionAttributeValues={":p": merged_preferences},
        )
        return (
            f"Successfully updated preferences for {user_id}. "
            f"Stored {len(merged_preferences)} total preference item(s)."
        )
    except ClientError as e:
        return f"Error updating preferences: {e.response['Error']['Message']}"


def _normalize_preferences(raw_preferences: Any) -> list[str]:
    """Converts stored preference data (legacy string or list) into a clean list."""
    if raw_preferences is None:
        return []

    if isinstance(raw_preferences, str):
        text = raw_preferences.strip()
        return [text] if text else []

    if isinstance(raw_preferences, list):
        normalized: list[str] = []
        for entry in raw_preferences:
            if isinstance(entry, str):
                text = entry.strip()
                if text:
                    normalized.append(text)
        return normalized

    return []


def _parse_incoming_preferences(new_preferences: str) -> list[str]:
    """Parses tool input into one or more preference notes."""
    text = (new_preferences or "").strip()
    if not text:
        return []

    if text.startswith("[") and text.endswith("]"):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return _normalize_preferences(parsed)
        except json.JSONDecodeError:
            pass

    # Split common compound inputs while preserving standalone notes.
    parts = re.split(r"[\n;]+", text)
    cleaned = [part.strip() for part in parts if part.strip()]
    return cleaned or [text]


def _merge_unique_preferences(existing: list[str], incoming: list[str]) -> list[str]:
    """Appends incoming preferences while deduplicating case-insensitively."""
    merged = list(existing)
    seen = {entry.casefold() for entry in existing}

    for entry in incoming:
        key = entry.casefold()
        if key not in seen:
            merged.append(entry)
            seen.add(key)

    return merged


def _format_preferences_for_context(preferences: list[str]) -> str:
    """Renders preference entries for prompt injection."""
    if not preferences:
        return "No explicit preferences stated yet."
    return " | ".join(preferences)


update_prefs_tool = FunctionTool.from_defaults(
    fn=update_user_preferences,
    name="update_user_preferences",
    description="Updates the user's movie preferences in the database. Use this when the user mentions likes, dislikes, or genres they enjoy."
)
