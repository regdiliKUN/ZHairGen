@echo off
chcp 65001 >nul
rem Re-run in a fresh cmd that reads this file as UTF-8 from the start; switching the code page
rem mid-file makes cmd lose its place after printing non-ASCII text (stray "is not recognized" errors).
if not "%ZB_UTF8_RUN%"=="1" (
  set "ZB_UTF8_RUN=1"
  cmd /d /c call "%~f0" %*
  exit /b
)
setlocal
rem ZHairGen installer.
rem  - engine + manual -> C:\ZHairGen\
rem  - plugin source   -> <ZBrush>\ZStartup\ZPlugs64\ZHairGen.txt
rem Then in ZBrush, once: ZScript > Load (Ctrl+Shift+L) > ZStartup\ZPlugs64\ZHairGen.txt
rem Usage: install.bat                                   (asks for language)
rem        install.bat zh^|en^|ja                          (default ZBrush folders)
rem        install.bat zh^|en^|ja "X:\path\ZBrush" 2025^|2022 (custom folder)

set "HERE=%~dp0"
set "LANG=%~1"
if "%LANG%"=="" (
  echo 请选择插件语言 / Choose the plugin language / 言語を選択:
  echo   1 = 中文 ^(Z插件 -^> 头发生成^)
  echo   2 = English ^(ZPlugin -^> ZHairGen^)
  echo   3 = 日本語 ^(Zプラグイン -^> 髪生成^)
  choice /c 123 /n /t 15 /d 1 /m "1 / 2 / 3 : "
  if errorlevel 3 (set "LANG=ja") else if errorlevel 2 (set "LANG=en") else (set "LANG=zh")
)

if not exist "%HERE%dist\ZHairGenEngine\ZHairGenEngine.exe" (
  echo [!] dist\ZHairGenEngine 不存在，请先运行 build_engine.bat / engine missing, run build_engine.bat
  goto done
)
for %%D in (C:\ZHairGen C:\ZHairGen\engine C:\ZHairGen\tmp C:\ZHairGen\out C:\ZHairGen\state C:\ZHairGen\docs) do if not exist "%%D" mkdir "%%D"
robocopy "%HERE%dist\ZHairGenEngine" "C:\ZHairGen\engine" /MIR /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 (echo [!] 复制计算程序失败 / engine copy failed & goto done)
copy /y "%HERE%docs\manual.html" "C:\ZHairGen\docs\manual.html" >nul
echo [OK] 计算程序 / engine -^> C:\ZHairGen\engine

if not "%~2"=="" (
  call :inst "%~2" "%~3"
  goto done
)
set "FOUND=0"
call :inst "D:\media work\Zbrush2025.0.1" 2025
call :inst "D:\media work\ZBrush 2022.0.5" 2022
call :inst "C:\Program Files\Maxon ZBrush 2025" 2025
call :inst "C:\Program Files\Maxon ZBrush 2024" 2025
call :inst "C:\Program Files\Maxon ZBrush 2023" 2025
call :inst "C:\Program Files\Pixologic\ZBrush 2022" 2022
if "%FOUND%"=="0" echo [!] 没找到 ZBrush，请用: install.bat zh "ZBrush文件夹" 2025
goto done

:inst
if not exist "%~1\ZStartup\ZPlugs64" goto :eof
set "VER=%~2"
if "%VER%"=="" set "VER=2025"
copy /y "%HERE%build\%LANG%\%VER%\ZHairGen.txt" "%~1\ZStartup\ZPlugs64\ZHairGen.txt" >nul
if exist "%~1\ZStartup\ZPlugs64\ZHairGen.zsc" del /q "%~1\ZStartup\ZPlugs64\ZHairGen.zsc"
echo [OK] %~1  ^(%VER%, %LANG%^)
set "FOUND=1"
goto :eof

:done
echo.
echo 下一步：打开 ZBrush，按 Ctrl+Shift+L（ZScript ^> Load），选 ZStartup\ZPlugs64\ZHairGen.txt 加载一次。
echo 之后每次启动都会自动出现在 Z插件 菜单里。
echo 次に ZBrush で Ctrl+Shift+L（ZScript ^> Load）を押し、ZStartup\ZPlugs64\ZHairGen.txt を一度読み込んでください。
if "%~1"=="" pause
