# OneBuk - Offline AI Learning Engine & Pipeline

This repository contains the Offline AI Learning Engine and dynamic knowledge generation pipelines.

## Setup Instructions for a New Device

Since large model files, database files, and virtual environments are ignored via `.gitignore` to keep the repository lightweight, follow these steps to get the project running on a new device:

### 1. Clone the Repository
```bash
git clone https://github.com/Abishek1709/OneBuk.git
cd OneBuk
```

### 2. Set Up Virtual Environment & Dependencies
Create and activate a virtual environment, then install the packages:

**On Windows (PowerShell/CMD):**
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**On macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Initialize the Databases
Create the local SQLite database structures (which are excluded from GitHub):
```bash
python setup_db.py
python create_db.py
```

### 4. Set Up Local AI Models
If the pipeline or engines require local AI weights (like `.gguf`, `.safetensors`, or `.bin` files inside `local_model/` or `models/`), ensure you download the models to their expected directories. You can run:
```bash
python scripts/download_gemma3.py
# or
python download_model.py
```

### 5. Running the Application
To launch the Flask development server:
```bash
python app.py
```
This will start the service locally, typically on `http://127.0.0.1:5000/`.
