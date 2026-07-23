#!/bin/bash
set -e

ONEBUK_DIR="/home/pi/onebuk"
BACKEND_DIR="$ONEBUK_DIR/backend"
FRONTEND_DIR="$ONEBUK_DIR/frontend"

echo "=== OneBuk Setup ==="
echo "This will take 10-20 minutes on first run."

# --- Backend Python environment ---
echo "[1/7] Creating Python virtual environment..."
cd "$BACKEND_DIR"
python3.11 -m venv venv
source venv/bin/activate

echo "[2/7] Installing Python dependencies..."
# Install CPU-only PyTorch first (for Raspberry Pi)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

# llama-cpp-python needs special flags for Pi ARM64
CMAKE_ARGS="-DLLAMA_BLAS=ON -DLLAMA_BLAS_VENDOR=OpenBLAS" \
  pip install llama-cpp-python==0.3.2 --no-cache-dir

pip install -r requirements.txt

deactivate

# --- Download models ---
echo "[3/7] Downloading Gemma 3 1B model..."
bash "$ONEBUK_DIR/scripts/download_model.sh"

echo "[4/7] Downloading MiniLM embedding model..."
# Download sentence-transformers model inside the venv so it's cached
source "$BACKEND_DIR/venv/bin/activate"
python -c "
from sentence_transformers import SentenceTransformer
print('Downloading all-MiniLM-L6-v2...')
model = SentenceTransformer('all-MiniLM-L6-v2', cache_folder='$BACKEND_DIR/models_cache')
print('Download complete.')
"
deactivate

# --- Frontend ---
echo "[5/7] Installing frontend dependencies & static assets..."
cd "$FRONTEND_DIR"

# Download Matter.js if not present
if [ ! -f "public/matter.min.js" ]; then
    echo "Downloading Matter.js..."
    wget -qO public/matter.min.js "https://cdnjs.cloudflare.com/ajax/libs/matter-js/0.19.0/matter.min.js"
fi

# We assume Inter fonts are bundled in public/fonts or downloaded here.
# (If a script step for downloading Inter is needed, it would be added here).

npm install

echo "[6/7] Building frontend for production..."
bash "$ONEBUK_DIR/scripts/build_frontend.sh"

# --- Database ---
echo "[7/7] Initialising database..."
cd "$BACKEND_DIR"
source venv/bin/activate
python3 -c "
import asyncio
from database import init_db
asyncio.run(init_db())
print('Database initialised.')
"
deactivate

# --- Systemd services ---
echo "[8/8] Installing systemd services..."
sudo cp "$ONEBUK_DIR/systemd/onebuk-backend.service" /etc/systemd/system/
sudo cp "$ONEBUK_DIR/systemd/onebuk-nginx.conf" /etc/nginx/sites-available/onebuk
sudo ln -sf /etc/nginx/sites-available/onebuk /etc/nginx/sites-enabled/onebuk
sudo rm -f /etc/nginx/sites-enabled/default

sudo systemctl daemon-reload
sudo systemctl enable onebuk-backend
sudo systemctl enable nginx
sudo systemctl start onebuk-backend
sudo systemctl start nginx

PI_IP=$(hostname -I | awk '{print $1}')
echo ""
echo "======================================"
echo "  OneBuk is running!"
echo "  Open: http://$PI_IP on any device"
echo "  on the same WiFi network."
echo "======================================"
