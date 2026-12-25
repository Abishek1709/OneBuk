from pydantic import ConfigDict
try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseModel as BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).parent

class Settings(BaseSettings):
    BASE_DIR: Path = BASE_DIR
    # Application
    APP_NAME: str = "OneBuk"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    # LLM Configuration
    USE_MOCK_LLM: bool = False
    USE_OLLAMA: bool = True
    OLLAMA_MODEL: str = "gemma3:1b"
    OLLAMA_URL: str = "http://localhost:11434"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8001

    # Database (Canonical Unified SQLite Database)
    DATABASE_DIR: Path = BASE_DIR.parent.parent / "DATABASE"
    DATABASE_PATH: str = str(BASE_DIR.parent.parent / "DATABASE" / "onebuk.db")
    DATABASE_URL: str = f"sqlite+aiosqlite:///{BASE_DIR.parent.parent}/DATABASE/onebuk.db"

    # Local Llama-cpp (Backup)
    MODEL_PATH: str = str(BASE_DIR / "models" / "gemma-3-1b-it-q4_k_m.gguf")
    N_CTX: int = 4096        # Gemma 3 1B supports 32K but we cap at 4096 for Pi/Laptop RAM
    N_THREADS: int = 4
    N_GPU_LAYERS: int = 0
    MAX_TOKENS: int = 1500
    TEMPERATURE: float = 0.7
    TEMP_ANALYTICAL: float = 0.1  # For pathing, scoring, detection
    TEMP_SYNTHESIS: float = 0.2   # For relationship building, simulations
    TEMP_CREATIVE: float = 0.3    # For narrative, questions
    TOP_P: float = 0.9
    REPEAT_PENALTY: float = 1.1

    # Data files
    MISCONCEPTIONS_PATH: str = str(BASE_DIR / "data" / "misconceptions.json")
    GRAPH_PATH: str = str(BASE_DIR / "data" / "physics_graph.json")
    CHALLENGES_PATH: str = str(BASE_DIR / "data" / "challenges.json")

    # Auth
    SECRET_KEY: str = "onebuk-offline-secret-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Static files (production)
    STATIC_DIR: str = str(BASE_DIR / "static")

    model_config = ConfigDict(env_file=".env")

settings = Settings()
