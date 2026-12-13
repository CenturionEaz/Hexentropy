@echo off
echo =======================================================
echo Building Hex Entropy for Web (pygbag WASM on Windows)
echo =======================================================

python -m pip show pygbag >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Installing pygbag WebAssembly builder...
    python -m pip install pygbag
)

echo Packaging WebAssembly game bundle...
python -m pygbag --build --template hexentropy\web\index_template.html hexentropy

echo.
echo Web build complete! Artifacts located in build\web\
echo To run local web server for testing:
echo    python -m http.server --directory build\web\ 8000
echo and navigate to http://localhost:8000
pause
