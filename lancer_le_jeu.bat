@echo off
cd /d "%~dp0"

if exist ".venv313\Scripts\python.exe" goto verifier_pygame

where py >nul 2>nul
if errorlevel 1 goto pas_python313
py -3.13 --version >nul 2>nul
if errorlevel 1 goto pas_python313

echo Preparation de Python 3.13 pour le jeu...
py -3.13 -m venv .venv313
if errorlevel 1 goto erreur

:verifier_pygame
if exist ".venv313\Lib\site-packages\pygame" goto lancer
echo Installation de Pygame...
".venv313\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto erreur

:lancer
".venv313\Scripts\python.exe" main.py
if errorlevel 1 goto erreur
exit /b 0

:pas_python313
echo.
echo Python 3.13 est requis (Pygame n'est pas disponible pour les autres versions).
echo 1. Installez Python 3.13 depuis https://www.python.org/downloads/ (cochez "Add to PATH" et "py launcher").
echo 2. Supprimez le dossier .venv313 s'il existe dans ce dossier.
echo 3. Relancez lancer_le_jeu.bat.
pause
exit /b 1

:erreur
echo.
echo Le lancement a echoue. Verifiez le message ci-dessus.
pause
exit /b 1
