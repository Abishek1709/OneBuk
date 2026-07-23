"""
Download Gemma 3 1B GGUF Model for IAECLS
──────────────────────────────────────────
Downloads the quantized model from HuggingFace for offline use.
Run once: python scripts/download_gemma3.py
"""

import os
import sys
import urllib.request
import hashlib

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "local_model", "gemma3")
MODEL_FILENAME = "gemma-3-1b-it-Q4_K_M.gguf"
MODEL_PATH = os.path.join(MODEL_DIR, MODEL_FILENAME)

# HuggingFace direct download URL (ggml-org quantized)
MODEL_URL = "https://huggingface.co/ggml-org/gemma-3-1b-it-GGUF/resolve/main/gemma-3-1b-it-Q4_K_M.gguf"


def download_with_progress(url, dest):
    """Download a file with a simple progress indicator."""
    print(f"📥 Downloading to: {dest}")
    print(f"   From: {url}")
    print()

    def progress_hook(block_num, block_size, total_size):
        downloaded = block_num * block_size
        if total_size > 0:
            pct = min(100, downloaded * 100 // total_size)
            mb_down = downloaded / (1024 * 1024)
            mb_total = total_size / (1024 * 1024)
            bar_len = 40
            filled = int(bar_len * pct / 100)
            bar = "█" * filled + "░" * (bar_len - filled)
            sys.stdout.write(f"\r   [{bar}] {pct}%  ({mb_down:.1f}/{mb_total:.1f} MB)")
            sys.stdout.flush()

    urllib.request.urlretrieve(url, dest, reporthook=progress_hook)
    print("\n")


def main():
    print("=" * 50)
    print("  IAECLS — Gemma 3 1B Model Downloader")
    print("=" * 50)
    print()
    print("📋 Model:    Gemma 3 1B Instruct (Q4_K_M quantized)")
    print(f"📂 Target:   {MODEL_PATH}")
    print("💾 Size:     ~700 MB")
    print("🖥️  Requires: ~1.5 GB RAM at runtime")
    print("   Works on: Raspberry Pi 5 (8GB) / Intel i3 / Any CPU")
    print()

    if os.path.exists(MODEL_PATH):
        size_mb = os.path.getsize(MODEL_PATH) / (1024 * 1024)
        print(f"✅ Model already exists ({size_mb:.1f} MB)")
        print("   Delete the file and re-run to re-download.")
        return

    os.makedirs(MODEL_DIR, exist_ok=True)

    try:
        download_with_progress(MODEL_URL, MODEL_PATH)
    except Exception as e:
        print(f"\n❌ Download failed: {e}")
        print("\nManual download:")
        print(f"  1. Visit: {MODEL_URL}")
        print(f"  2. Save to: {MODEL_PATH}")
        if os.path.exists(MODEL_PATH):
            os.remove(MODEL_PATH)
        sys.exit(1)

    # Verify
    size_mb = os.path.getsize(MODEL_PATH) / (1024 * 1024)
    if size_mb < 100:
        print(f"⚠️  File seems too small ({size_mb:.1f} MB). May be corrupted.")
        os.remove(MODEL_PATH)
        sys.exit(1)

    print(f"✅ Download complete! ({size_mb:.1f} MB)")
    print()
    print("Next steps:")
    print("  1. Install llama-cpp-python:  pip install llama-cpp-python")
    print("  2. Run the app:              python app.py")


if __name__ == "__main__":
    main()
