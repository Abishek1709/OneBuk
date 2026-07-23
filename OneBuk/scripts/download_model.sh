#!/bin/bash
set -e

MODEL_DIR="/home/pi/onebuk/backend/models_cache"
MODEL_FILE="$MODEL_DIR/gemma-3-1b-it-q4_k_m.gguf"

# Gemma 3 1B Instruct — Q4_K_M quantisation (~870MB)
# Hosted on Hugging Face by bartowski (reliable mirror)
MODEL_URL="https://huggingface.co/bartowski/gemma-3-1b-it-GGUF/resolve/main/gemma-3-1b-it-Q4_K_M.gguf"

mkdir -p "$MODEL_DIR"

if [ -f "$MODEL_FILE" ]; then
  echo "Gemma 3 1B already exists at $MODEL_FILE. Skipping download."
  exit 0
fi

# Remove old Gemma 2 model if present
OLD_MODEL="$MODEL_DIR/gemma-2-1b-it-Q4_K_M.gguf"
if [ -f "$OLD_MODEL" ]; then
  echo "Removing old Gemma 2 1B model..."
  rm "$OLD_MODEL"
fi

echo "Downloading Gemma 3 1B IT Q4_K_M (~870MB)..."
echo "This requires internet connection (one-time only)."
wget -c -O "$MODEL_FILE" "$MODEL_URL" --show-progress

echo ""
echo "Model downloaded: $MODEL_FILE"
ls -lh "$MODEL_FILE"
echo ""
echo "Gemma 3 1B key advantages over Gemma 2 1B:"
echo "  ✓ Context window: 4096 tokens (was 2048)"
echo "  ✓ Better instruction following"
echo "  ✓ Stronger reasoning about complex prompts"
echo "  ✓ RAM: ~950MB (Pi 4 8GB handles this comfortably)"
