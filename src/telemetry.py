"""Telemetry setup shared by CLI and API entry points."""


def start_telemetry() -> None:
    import phoenix as px
    from openinference.instrumentation.llama_index import LlamaIndexInstrumentor
    from phoenix.otel import register

    if px.active_session():
        print("📊 Phoenix is already running.")
        return

    print("🚀 Launching Arize Phoenix Tracing Server...")
    px.launch_app()

    from src.settings import PHOENIX_ENDPOINT, PHOENIX_PROJECT_NAME

    tracer_provider = register(
        project_name=PHOENIX_PROJECT_NAME,
        endpoint=PHOENIX_ENDPOINT,
    )
    LlamaIndexInstrumentor().instrument(tracer_provider=tracer_provider)
