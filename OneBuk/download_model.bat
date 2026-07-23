@echo off
setlocal

set "MODEL_URL=https://huggingface.co/bartowski/gemma-3-1b-it-GGUF/resolve/main/gemma-3-1b-it-Q4_K_M.gguf"
set "DEST_DIR=backend\models_cache"
set "DEST_FILE=%DEST_DIR%\gemma-3-1b-it-Q4_K_M.gguf"

if not exist "%DEST_DIR%" mkdir "%DEST_DIR%"

echo.
echo ============================================================
echo OneBuk: Downloading Gemma 3 1B IT (Q4_K_M)
echo ============================================================
echo Destination: %DEST_FILE%
echo.

if exist "%DEST_FILE%" (
    echo Model already exists at %DEST_FILE%. Skipping download.
    exit /b 0
)

echo Downloading via curl...
curl -L -o "%DEST_FILE%" "%MODEL_URL%"

if %ERRORLEVEL% equ 0 (
    echo.
    echo Download successful!
) else (
    echo.
    echo Download failed. Please check your internet connection or download manually from:
    echo %MODEL_URL%
)

pause
