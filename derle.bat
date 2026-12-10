@echo off
rem Iki exe uretir (Python 3 ve "pip install pyinstaller pillow" gerekir):
rem   dist\PixelBen.exe                  -> senin karakterin (config.json)
rem   dist\sevgili\PixelSevgilim.exe     -> onun karakteri (sevgili\config.json)
cd /d "%~dp0"
python ikon.py || goto :hata
python ikon.py sevgili\config.json || goto :hata
python -m PyInstaller --noconfirm --onefile --windowed --name PixelBen --icon ikon.ico --add-data "config.json;." main.py || goto :hata
python -m PyInstaller --noconfirm --onefile --windowed --name PixelSevgilim --icon sevgili\ikon.ico --distpath dist\sevgili --add-data "sevgili\config.json;." main.py || goto :hata
copy /y config.json dist\config.json >nul
copy /y sevgili\config.json dist\sevgili\config.json >nul
echo.
echo Hazir:
echo   dist\PixelBen.exe                 (senin karakterin - onun bilgisayarina)
echo   dist\sevgili\PixelSevgilim.exe    (onun karakteri  - senin bilgisayarina)
echo Yanlarindaki config.json ile mesajlari/renkleri degistirebilirsin.
pause
exit /b 0
:hata
echo Derleme basarisiz oldu.
pause
exit /b 1
