"""ai-ticker API: a live market terminal for AI models, tools and repos."""
from fastapi import FastAPI

app = FastAPI(title="ai-ticker", version="0.1.0")


@app.get("/health")
def health():
    return {"ok": True}
