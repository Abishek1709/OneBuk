from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from pathlib import Path
import logging
import aiosqlite

from config import settings
from database import init_db
from models.llm import get_llm

# All routers
from routes.auth       import router as auth_router
from routes.diagnostic import router as diagnostic_router
from features.f07_concept_map.routes import router as graph_router
from features.f01_companion.routes import router as chat_router
from features.f05_challenge_arena.routes import router as challenge_router
from features.f03_simulation_lab.routes import router as simulation_router
from routes.admin      import router as admin_router
from features.f02_pdf_brain.routes import router as ingest_router
from routes.evolution import router as evolution_router
from features.f09_exam_prep.routes import router as exam_router
from features.f17_formula_forge.routes import router as formula_router
from features.f04_writing_workshop.routes import router as writing_router
from features.f19_time_machine.routes import router as timemachine_router
from features.f11_daily_spark.routes import router as spark_router
from features.f08_story_mode.routes import router as story_router
from features.f16_game_library.routes import router as game_router
from features.f18_debate_club.routes import router as debate_router
from features.f20_curiosity_corner.routes import router as curiosity_router
from features.f06_talent_stage.routes import router as stage_router
from features.f10_voice_mode.routes import router as voice_router
from features.f12_parent_window.routes import router as parent_router
from features.f13_peer_tutor.routes import router as peer_router
from features.f14_multilingual.routes import router as translate_router
from features.f21_update_engine.routes import router as system_router
from features.f22_mindful_pause.routes import router as pause_router
from features.f23_class_radio.routes import router as radio_router
from routes.books import router as books_router
from routes.cognitive import router as cognitive_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("onebuk")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────────────────────
    logger.info("Starting OneBuk...")
    await init_db()

    logger.info("Initializing LLM Engine (Gemma 3)...")
    try:
        from core.llm_service import get_llm, ensure_ollama_model
        get_llm()
        await ensure_ollama_model()
        logger.info("LLM Engine ready.")
    except Exception as e:
        logger.error(f"LLM Load failed: {e}")

    # Pre-load MiniLM if books exist
    try:
        async with aiosqlite.connect(settings.DATABASE_PATH) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT COUNT(*) as n FROM book_sources WHERE status='complete'"
            )
            row = await cursor.fetchone()
            if row and row["n"] > 0:
                logger.info(f"Found {row['n']} ingested book(s) — loading MiniLM...")
                from pipeline.embedding_engine import get_embedding_model
                get_embedding_model()
                logger.info("MiniLM ready.")
    except Exception as e:
        logger.debug(f"MiniLM preload skipped: {e}")

    logger.info("OneBuk is ready.")
    yield

    # ── Shutdown ─────────────────────────────────────────────────────────────
    logger.info("Shutting down OneBuk.")


app = FastAPI(
    title="OneBuk API",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routes
app.include_router(auth_router)
app.include_router(diagnostic_router)
app.include_router(graph_router)
app.include_router(chat_router)
app.include_router(challenge_router)
app.include_router(simulation_router)
app.include_router(admin_router)
app.include_router(ingest_router)
app.include_router(evolution_router)
app.include_router(exam_router)
app.include_router(formula_router)
app.include_router(writing_router)
app.include_router(timemachine_router)
app.include_router(spark_router)
app.include_router(story_router)
app.include_router(game_router)
app.include_router(debate_router)
app.include_router(curiosity_router)
app.include_router(stage_router)
app.include_router(voice_router)
app.include_router(parent_router)
app.include_router(peer_router)
app.include_router(translate_router)
app.include_router(system_router)
app.include_router(pause_router)
app.include_router(radio_router)
app.include_router(books_router)
app.include_router(cognitive_router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}


@app.get("/api/health/memory")
async def memory_health():
    from models.llm import check_memory_pressure, _llm_instance
    mem = check_memory_pressure()
    return {
        "model_loaded": _llm_instance is not None,
        "memory": mem,
        "warning": mem.get("pressure") == "high",
    }


# Serve React frontend (production build)
static_dir = Path(settings.STATIC_DIR)
if static_dir.exists():
    assets_dir = static_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        if full_path.startswith("api"):
            return None # Let FastAPI handle API routes
        return FileResponse(str(static_dir / "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
