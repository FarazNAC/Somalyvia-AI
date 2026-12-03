@echo off
cd /d "%~dp0"

if exist "Somalyvia.exe" (
    "Somalyvia.exe"
) else (
    py -3.15 Somalyvia.py
)

cmd /k
