# Movie Recommender Agent

An AI movie concierge with a FastAPI backend, Streamlit UI, Ollama-powered recommendations, TMDB lookups, DynamoDB-backed user memory, and optional Arize Phoenix tracing.

## What it does

- Lets a user chat with a movie recommendation agent.
- Uses TMDB to discover and search for movies.
- Stores user preferences and chat history in DynamoDB.
- Exposes a FastAPI backend for the chat API.
- Provides a Streamlit interface for the UI.
- Can emit traces to Arize Phoenix for observability.

## Tech Stack

- Python 3.11
- FastAPI
- Streamlit
- LlamaIndex
- Ollama
- AWS DynamoDB
- TMDB API
- Arize Phoenix
- Docker and Docker Compose

## Project Layout

- `src/api.py` - FastAPI app and `/chat` and `/health` endpoints
- `src/ui.py` - Streamlit frontend
- `src/agent.py` - Agent setup and tool wiring
- `src/settings.py` - Environment-based configuration
- `src/prompts.py` - System prompt and guardrails
- `src/telemetry.py` - Phoenix tracing setup
- `docker-compose.yml` - Local development stack with source mounts
- `docker-compose.prod.yml` - Production compose file that pulls a built image

## Prerequisites

For local development you will need:

- Docker Desktop, or Docker Engine plus Docker Compose
- Access to an Ollama server
- AWS credentials that can access DynamoDB
- A TMDB API key

If you run the app without Docker, you also need Python 3.11 and `pip`.

## Configuration

The app reads configuration from `.env` and environment variables. A typical `.env` file should include values like:

- `OLLAMA_BASE_URL`
- `API_URL`
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_REGION`
- `TMDB_API_KEY`

See `src/settings.py` for the default values used when a variable is not set.

## Run Locally with Docker

This is the recommended way to work on the project.

1. Make sure your `.env` file is present in the project root.
2. Start the stack:

```bash
docker compose up --build
```

3. Open the UI at `http://localhost:8501`.
4. The API will be available at `http://localhost:8000`.

The local compose file bind-mounts `src/` into the container, so changes you save in the source code are reflected without rebuilding the image every time.

## Run Locally without Docker

If you want to run the Python app directly:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Then start the backend and frontend in separate terminals:

```bash
uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload
```

```bash
streamlit run src/ui.py --server.address=0.0.0.0
```

## API Endpoints

- `GET /health` - health check and basic runtime info
- `POST /chat` - chat endpoint used by the Streamlit UI

Example request body for `/chat`:

```json
{
	"user_id": "guest",
	"message": "Recommend a sci-fi movie"
}
```

## Optional GitHub Deployment

The repo also includes a GitHub Actions workflow for building a Docker image and pushing it to GitHub Container Registry, plus a separate production compose file for pulling that image on a server.

That flow is useful later if you want to deploy the app to an online server, but it is not required for local development.

## Notes

- The app uses DynamoDB for persistent user profile and chat history data.
- The agent only updates preferences when the user explicitly states them.
- Phoenix tracing is started automatically when the API or CLI entrypoint runs.
- The production compose file does not mount local source code. It is meant for a built image, not live editing.
