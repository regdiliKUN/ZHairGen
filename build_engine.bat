@echo off
REM Rebuild the ZScript files and the frozen engine (needs Python 3 + numpy + scipy + pyinstaller).
cd /d "%~dp0"
python zscript\generate_plugin.py || goto :err
python -m PyInstaller --noconfirm --clean --onedir --windowed --name ZHairGenEngine --paths engine --hidden-import hairgen --exclude-module matplotlib --exclude-module pandas --exclude-module PIL --exclude-module tkinter --distpath dist --workpath "%TEMP%\zhg_build" --specpath "%TEMP%\zhg_build" engine\hairgen_cli.py || goto :err
echo BUILD OK
goto :eof
:err
echo BUILD FAILED
exit /b 1
