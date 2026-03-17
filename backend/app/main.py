from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import chat, checklist, collections, evaluation, ingest, profiles, search, yachts

app = FastAPI(
    title="Yacht Advisor API",
    description="AI-powered yacht purchase evaluation system",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ingest.router)
app.include_router(collections.router)
app.include_router(search.router)
app.include_router(chat.router)
app.include_router(yachts.router)
app.include_router(profiles.router)
app.include_router(checklist.router)
app.include_router(evaluation.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
