@echo off
rem PixelBen.exe'yi uretir (Python 3 ve "pip install pyinstaller pillow" gerekir).
cd /d "%~dp0"
python ikon.py || goto :hata
python -m PyInstaller --noconfirm --onefile --windowed --name PixelBen --icon ikon.ico --add-data "config.json;." main.py || goto :hata
copy /y config.json dist\config.json >nul
echo.
echo Hazir: dist\PixelBen.exe  (yanindaki config.json ile mesajlari/renkleri degistirebilirsin)
pause
exit /b 0
:hata
echo Derleme basarisiz oldu.
pause
exit /b 1
