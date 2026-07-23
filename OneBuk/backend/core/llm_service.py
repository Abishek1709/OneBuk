"""
Shared LLM Service.
Provides a unified interface for streaming and non-streaming generation via Gemma 3 / Ollama.
"""

import asyncio
import json
import httpx
import logging
import psutil
from typing import AsyncGenerator, List, Dict
from pathlib import Path
from config import settings

# Try importing llama_cpp
try:
    from llama_cpp import Llama
except ImportError:
    Llama = None

logger = logging.getLogger("onebuk.core.llm")

# ─── Singleton ──────────────────────────────────────────────────────────────

_llm_instance: "Llama" = None

def get_llm() -> "Llama":
    global _llm_instance
    if _llm_instance is None:
        if settings.USE_MOCK_LLM or not Llama:
            logger.info("Using Mock LLM mode (Llama-cpp not available or disabled).")
            return None
            
        logger.info(f"Loading Gemma 3 from {settings.MODEL_PATH}...")
        model_path = Path(settings.MODEL_PATH)
        if not model_path.exists():
            logger.warning(f"Model not found at {settings.MODEL_PATH}. Local inference disabled.")
            return None
            
        _llm_instance = Llama(
            model_path=str(model_path),
            n_ctx=settings.N_CTX,
            n_threads=settings.N_THREADS,
            n_gpu_layers=settings.N_GPU_LAYERS,
            verbose=False,
            chat_format="gemma",   # Gemma instruction format
        )
        logger.info("Gemma 3 loaded successfully via llama-cpp.")
    return _llm_instance

# ─── Ollama Check ────────────────────────────────────────────────────────────

async def check_ollama() -> bool:
    """Checks if Ollama is running."""
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{settings.OLLAMA_URL}/api/tags", timeout=1.0)
            return resp.status_code == 200
    except:
        return False

async def ensure_ollama_model():
    """Ensures the configured model is pulled in Ollama."""
    if not await check_ollama():
        return
        
    try:
        async with httpx.AsyncClient() as client:
            # Check if model exists
            resp = await client.get(f"{settings.OLLAMA_URL}/api/tags")
            models = [m["name"] for m in resp.json().get("models", [])]
            
            if settings.OLLAMA_MODEL not in models and f"{settings.OLLAMA_MODEL}:latest" not in models:
                logger.info(f"Model {settings.OLLAMA_MODEL} not found. Pulling from Ollama...")
                await client.post(f"{settings.OLLAMA_URL}/api/pull", json={"name": settings.OLLAMA_MODEL}, timeout=None)
                logger.info(f"Model {settings.OLLAMA_MODEL} pulled successfully.")
    except Exception as e:
        logger.error(f"Failed to ensure Ollama model: {e}")

# ─── Gemma 3 chat template ───────────────────────────────────────────────────

def build_gemma_prompt(system_prompt: str, history: List[Dict], user_message: str) -> str:
    """
    Gemma 3 IT format:
      <start_of_turn>user
      {system_prompt}\n\n{message}<end_of_turn>
      <start_of_turn>model
    """
    parts = []
    
    # Prepend system prompt to the first user message if present
    if history:
        for i, msg in enumerate(history):
            role = "user" if msg["role"] == "user" else "model"
            content = msg["content"]
            if i == 0 and role == "user" and system_prompt:
                content = f"{system_prompt}\n\n{content}"
            parts.append(f"<start_of_turn>{role}\n{content}<end_of_turn>")
        parts.append(f"<start_of_turn>user\n{user_message}<end_of_turn>")
    else:
        content = f"{system_prompt}\n\n{user_message}" if system_prompt else user_message
        parts.append(f"<start_of_turn>user\n{content}<end_of_turn>")

    parts.append("<start_of_turn>model\n")
    return "\n".join(parts)

# ─── Async inference ─────────────────────────────────────────────────────────

async def generate_response(
    system_prompt: str,
    history: List[Dict],
    user_message: str,
    temperature: float = None,
) -> str:
    """Non-streaming response. Prioritizes Ollama, then Llama-cpp, then Mock."""
    
    if temperature is None:
        temperature = settings.TEMPERATURE
        
    # 1. Try Ollama (Best for Laptop)
    if settings.USE_OLLAMA and await check_ollama():
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(f"{settings.OLLAMA_URL}/api/chat", json={
                    "model": settings.OLLAMA_MODEL,
                    "messages": ([{"role": "system", "content": system_prompt}] if system_prompt else []) + 
                                history + [{"role": "user", "content": user_message}],
                    "stream": False,
                    "options": {"temperature": temperature, "num_predict": settings.MAX_TOKENS}
                }, timeout=300.0)
                return resp.json()["message"]["content"]
        except Exception as e:
            logger.error(f"Ollama error: {e}")

    # 2. Try Local Llama-cpp (Best for Pi)
    llm = get_llm()
    if llm:
        def _run():
            prompt = build_gemma_prompt(system_prompt, history, user_message)
            output = llm(
                prompt,
                max_tokens=settings.MAX_TOKENS,
                temperature=temperature,
                top_p=settings.TOP_P,
                repeat_penalty=settings.REPEAT_PENALTY,
                stop=["<end_of_turn>", "<start_of_turn>"],
            )
            return output["choices"][0]["text"].strip()
        return await asyncio.to_thread(_run)

    # 3. Fallback to Mock
    await asyncio.sleep(0.5)
    if "JSON" in (system_prompt or "") or "Extract" in user_message:
        return json.dumps({
            "concepts": [], "relationships": [], "misconceptions": [], "challenges": []
        })
    return f"[MOCK] No AI Engine detected. Prompt: {user_message[:50]}..."

async def generate_streaming(
    system_prompt: str,
    history: List[Dict],
    user_message: str,
    temperature: float = None,
) -> AsyncGenerator[str, None]:
    """Streaming response via SSE."""
    
    if temperature is None:
        temperature = settings.TEMPERATURE
        
    # 1. Try Ollama (Best for Laptop)
    if settings.USE_OLLAMA and await check_ollama():
        try:
            async with httpx.AsyncClient() as client:
                async with client.stream("POST", f"{settings.OLLAMA_URL}/api/chat", json={
                    "model": settings.OLLAMA_MODEL,
                    "messages": ([{"role": "system", "content": system_prompt}] if system_prompt else []) + 
                                history + [{"role": "user", "content": user_message}],
                    "stream": True,
                    "options": {"temperature": temperature}
                }, timeout=300.0) as response:
                    async for line in response.aiter_lines():
                        if line:
                            data = json.loads(line)
                            if not data.get("done"):
                                yield data["message"]["content"]
                return
        except Exception as e:
            logger.error(f"Ollama stream error: {e}")

    # 2. Try Local Llama-cpp (Best for Pi)
    llm = get_llm()
    if llm:
        queue: asyncio.Queue = asyncio.Queue()
        loop = asyncio.get_event_loop()

        def _stream_worker():
            try:
                prompt = build_gemma_prompt(system_prompt, history, user_message)
                for chunk in llm(
                    prompt,
                    max_tokens=settings.MAX_TOKENS,
                    temperature=temperature,
                    top_p=settings.TOP_P,
                    repeat_penalty=settings.REPEAT_PENALTY,
                    stop=["<end_of_turn>", "<start_of_turn>"],
                    stream=True,
                ):
                    text = chunk["choices"][0]["text"]
                    if text:
                        loop.call_soon_threadsafe(queue.put_nowait, text)
            except Exception as e:
                loop.call_soon_threadsafe(queue.put_nowait, f"\n[Error: {e}]")
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, None)

        loop.run_in_executor(None, _stream_worker)
        while True:
            chunk = await queue.get()
            if chunk is None: break
            yield chunk
        return

    # 3. Fallback to Mock
    mock_text = f"[MOCK] Ollama/Llama-cpp not found. Using Mock AI. \n\nYou said: \"{user_message[:50]}...\""
    for word in mock_text.split():
        yield word + " "
        await asyncio.sleep(0.04)

def check_memory_pressure() -> Dict:
    """Returns system memory stats for health checks."""
    mem = psutil.virtual_memory()
    return {
        "total_gb": round(mem.total / (1024**3), 2),
        "available_gb": round(mem.available / (1024**3), 2),
        "percent": mem.percent,
        "pressure": "high" if mem.percent > 85 else "low"
    }
