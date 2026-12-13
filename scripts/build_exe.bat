@echo off
echo =======================================================
echo Building Hex Entropy Desktop Executable (Windows)
echo =======================================================

python scripts\build_exe.py
if %ERRORLEVEL% EQU 0 (
    echo.
    echo Build completed successfully!
    echo Binary available at: dist\HexEntropy.exe
) else (
    echo.
    echo Build failed with error code %ERRORLEVEL%
)
pause
