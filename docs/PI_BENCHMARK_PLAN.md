# ONEBUK / IAECLS — Raspberry Pi 4 Benchmark Plan (Phase 0.5)
**Document Version:** 1.0.0  
**Status:** Verification Protocol  
**Target Hardware:** Raspberry Pi 4 Model B (8GB RAM, Quad Cortex-A72 @ 1.5GHz)  

---

## 1. Benchmark Objectives

To replace planning estimates with **empirical measurements** on physical hardware, this protocol establishes a standardized benchmark script (`scripts/benchmark_pi.py`) that runs directly on the Raspberry Pi 4.

---

## 2. Benchmark Measurement Matrix

| Metric Category | Specific Test Parameter | Measurement Method | Target Baseline (Pi 4 8GB) |
|---|---|---|---|
| **System Footprint** | Cold startup time | `time python -m backend.main` | $< 3.5$ seconds |
| **System Footprint** | Idle RAM usage | `psutil.virtual_memory().used` | $< 250$ MB (App + DB, pre-LLM) |
| **System Footprint** | Idle CPU usage | `psutil.cpu_percent(interval=5)` | $< 2.0\%$ |
| **Database I/O** | 1,000 read queries (BKT state) | Python `time.perf_counter()` | $< 15$ ms total ($< 15\mu$s / query) |
| **Database I/O** | 100 write transactions (WAL mode) | Python `time.perf_counter()` | $< 50$ ms total ($< 500\mu$s / write) |
| **Cognitive Core** | BKT update + Ebbinghaus decay | Isolated Python unit execution | $< 1.5$ milliseconds |
| **Cognitive Core** | Dynamic DAG prerequisite search | NetworkX traversal ($N=50, E=120$) | $< 1.0$ millisecond |
| **Physics Solver** | DC MNA solver (6 nodes, 8 branches)| Linear equation solver ($Ax = b$) | $< 3.0$ milliseconds |
| **LLM Inference** | Time to First Token (TTFT) | llama-cpp callback start timer | $< 2.5$ seconds |
| **LLM Inference** | Generation throughput | Tokens generated / generation time | $\ge 3.5$ tokens / second |
| **LLM Inference** | Total turn latency (70 tokens) | Prompt submission $\to$ stream complete| $< 18.0$ seconds |
| **Thermals** | CPU temperature under 5-turn chat | `/sys/class/thermal/thermal_zone0/temp` | $\le 72^\circ\text{C}$ (No clock throttle) |

---

## 3. Benchmark Execution Protocol

The benchmark runner will be invoked as:
```bash
python scripts/benchmark_pi.py --output docs/benchmarks/pi4_baseline_$(date +%Y%m%d).json
```

It outputs a structured JSON report capturing:
1. Exact hardware model, CPU revision, and firmware clock.
2. Kernel version, Python version, and compiler flags.
3. Quantized model file hash, context size, and thread count.
4. Tabular pass/fail results against the baseline targets above.
