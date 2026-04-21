"""Tools to make API calls to the TMDB movie database."""

import requests
from llama_index.core.tools import FunctionTool

from settings import TMDB_API_KEY, TMDB_REQUEST_TIMEOUT


def search_tmdb_movies(query: str) -> str:
    """
    Searches TMDB for a SPECIFIC movie title.
    Use this tool to verify the plot, release date, and details of a movie you want to recommend.
    DO NOT use this tool for vague searches like "sci-fi movies" or "good comedies".
    """
    if not TMDB_API_KEY:
        return "Error: TMDB_API_KEY environment variable is missing."

    url = f"https://api.themoviedb.org/3/search/movie?query={query}&api_key={TMDB_API_KEY}"

    try:
        response = requests.get(url, timeout=TMDB_REQUEST_TIMEOUT)
        response.raise_for_status()
        results = response.json().get("results", [])

        if not results:
            return f"No movies found for title query: '{query}'. Try a different title."

        formatted_results = [
            f"Title: {m.get('title')}, Release Date: {m.get('release_date')}, Overview: {m.get('overview')}"
            for m in results[:3]
        ]
        return "\n---\n".join(formatted_results)

    except requests.exceptions.RequestException as e:
        return f"Failed to query TMDB API: {str(e)}"


def discover_tmdb_movies(genre: str) -> str:
    """
    Discovers popular movies based on a specific genre.
    Use this tool when you need to find new movie ideas for a user based on their preferences.
    Valid genres to pass into this tool are: action, comedy, drama, horror, romance, sci-fi, thriller.
    """
    if not TMDB_API_KEY:
        return "Error: TMDB_API_KEY environment variable is missing."

    genre_map = {
        "action": "28",
        "comedy": "35",
        "drama": "18",
        "horror": "27",
        "romance": "10749",
        "sci-fi": "878",
        "thriller": "53",
    }

    genre_id = genre_map.get(genre.lower())

    if not genre_id:
        return f"Error: '{genre}' is not a valid genre ID. You must use one of: {', '.join(genre_map.keys())}"

    url = f"https://api.themoviedb.org/3/discover/movie?with_genres={genre_id}&sort_by=popularity.desc&api_key={TMDB_API_KEY}"

    try:
        response = requests.get(url, timeout=TMDB_REQUEST_TIMEOUT)
        response.raise_for_status()
        results = response.json().get("results", [])

        if not results:
            return f"No movies found for genre: {genre}"

        formatted_results = [
            f"Title: {m.get('title')}, Release Date: {m.get('release_date')}, Overview: {m.get('overview')}"
            for m in results[:5]
        ]
        return "\n---\n".join(formatted_results)

    except requests.exceptions.RequestException as e:
        return f"Failed to query TMDB API: {str(e)}"


# Wrap both functions into LlamaIndex tools
tmdb_search_tool = FunctionTool.from_defaults(fn=search_tmdb_movies)
tmdb_discover_tool = FunctionTool.from_defaults(fn=discover_tmdb_movies)
