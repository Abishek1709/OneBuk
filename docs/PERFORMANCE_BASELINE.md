# ONEBUK / IAECLS — Performance Baseline & Raspberry Pi 4 Resource Budget (Phase 0)
**Document Version:** 1.0.0  
**Target Hardware:** Raspberry Pi 4 Model B (8GB RAM, Broadcom BCM2711 Quad-core Cortex-A72 @ 1.5GHz)  
**Storage Target:** MicroSD (Class 10 / A2) or USB 3.0 SSD  

---

## 1. Physical Hardware Constraints & Boundaries

| Parameter | Raspberry Pi 4 Specification | Engineering Implication |
|---|---|---|
| **CPU** | 4x ARM Cortex-A72 @ 1.5 GHz | No AVX2/AVX-512 vector instructions. Limited NEON SIMD. Floating-point matrix multiplication is slow. |
| **GPU** | VideoCore VI @ 500 MHz | No CUDA/ROCm. Vulkan/OpenCL acceleration is negligible for LLMs. All AI inference is CPU-only. |
| **RAM** | 8 GB LPDDR4-2400 (shared) | Ample RAM for lightweight models, but memory bandwidth (~4–6 GB/s) is the primary throughput bottleneck for LLM token generation. |
| **Storage I/O** | MicroSD (~20–40 MB/s random read) | Heavy database writes and reading large model files will cause I/O stalls. WAL mode in SQLite and memory-mapped files are essential. |
| **Thermals** | Passive heatsink / Small 5V fan | Sustained 100% CPU usage across 4 cores causes thermal throttling from 1.5 GHz down to 1.0 GHz or 600 MHz after 3–5 minutes. |

---

## 2. Memory Budget (8GB Total RAM)

```text
┌────────────────────────────────────────────────────────────────────────┐
│ TOTAL SYSTEM RAM: 8,192 MB                                             │
├───────────────────┬────────────────────────────────────────────────────┤
│ OS + System       │ ~450 MB  (Raspberry Pi OS 64-bit Lite / Desktop)  │
│ SQLite + Web App  │ ~120 MB  (FastAPI / Uvicorn / Async Event Bus)     │
│ Knowledge Graph   │  ~25 MB  (NetworkX Directed Graph in memory)       │
│ Gemma 3 1B Q4_K_M │ ~950 MB  (llama-cpp-python, n_ctx=2048, 4 threads) │
│ MiniLM Embeddings │ ~180 MB  (Pre-computed vectors, loaded on demand)  │
│ Circuit Physics   │  ~10 MB  (Deterministic Nodal / Mesh solver)       │
├───────────────────┼────────────────────────────────────────────────────┤
│ ACTIVE PEAK USAGE │ ~1,735 MB                                          │
│ SAFE HEADROOM     │ ~6,457 MB  (Prevents swapping, protects MicroSD)   │
└───────────────────┴────────────────────────────────────────────────────┘
```

> [!CAUTION]
> If PyTorch (`torch==2.12.0`) and Torch Geometric are kept, idle RAM jumps by **~750 MB**, and memory allocations spike unpredictably. Since `tgnkt_model.py` uses untrained random weights, **removing PyTorch saves nearly 1GB of RAM with zero loss of functionality**.

---

## 3. Inference Latency & Token Budget

### LLM Inference Benchmark (Gemma 3 1B Q4_K_M on 4x Cortex-A72 @ 1.5GHz)
- **Time to First Token (TTFT):** ~1.8 – 2.5 seconds (context prompt evaluation)
- **Generation Speed:** ~3.5 to 5.2 tokens / second
- **Context Window:** Capped at 2,048 tokens (4,096 tokens doubles KV cache memory and slows generation)

### Impact on Current Architecture vs. Optimized Architecture

| Interaction Mode | Current Turn Flow | Estimated Latency on Pi 4 | Optimized Turn Flow | Optimized Latency on Pi 4 |
|---|---|---|---|---|
| **Student Chat / Doubt** | 3 sequential LLM calls (`interpret` + `tutor` + `readiness`) | **75 – 120 seconds** ❌ (Unusable) | 1 unified prompt with structured extraction | **12 – 18 seconds** (with SSE streaming) |
| **Answer Evaluation** | Rule check + LLM linguistic classification | **25 – 35 seconds** | Deterministic regex / token matching + rule engine | **< 10 milliseconds** ⚡ |
| **Prerequisite Jump-Back** | Ad-hoc checks across multiple DBs | Inconsistent | In-memory NetworkX DFS / Dijkstra traversal | **< 2 milliseconds** ⚡ |
| **Simulation Verification** | Series-only loop | Instant (< 1ms) | Kirchhoff Nodal Matrix Solver ($N \le 12$) | **< 5 milliseconds** ⚡ |

---

## 4. Concurrency & Thermal Strategy for Pi 4

1. **Strict Thread Budgeting:**
   - LLM inference threads: `N_THREADS = 3` (leaves 1 core free for OS, HTTP event loop, and sensor polling to prevent system freezing).
2. **Thermal Guardrails:**
   - The Governor must monitor `/sys/class/thermal/thermal_zone0/temp`.
   - If CPU temperature exceeds **72°C**, throttle inference temperature and insert a 500ms cooling pause between heavy operations.
3. **Storage I/O Protection:**
   - Enable SQLite `PRAGMA journal_mode = WAL;` and `PRAGMA synchronous = NORMAL;`.
   - Batch analytics writes instead of committing to disk on every keystroke.
