@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher not found. Install 64-bit Python 3.12 from python.org and enable the py launcher.
  exit /b 1
)

py -3.12 --version >nul 2>nul
if errorlevel 1 (
  echo Python 3.12 not found. Install 64-bit Python 3.12 from python.org.
  exit /b 1
)

if not exist .venv-windows\Scripts\python.exe (
  py -3.12 -m venv .venv-windows
  if errorlevel 1 exit /b 1
)

.venv-windows\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 exit /b 1
.venv-windows\Scripts\python.exe -m pip install -r requirements-windows.txt
if errorlevel 1 exit /b 1

if exist .build-windows rmdir /s /q .build-windows
if exist .build-windows (
  echo ERROR: Could not remove the previous Windows build staging directory.
  exit /b 1
)
mkdir .build-windows\wheelhouse
if errorlevel 1 exit /b 1
.venv-windows\Scripts\python.exe -m pip download --no-deps --no-binary=:all: --dest .build-windows pyatem==0.10.0
if errorlevel 1 exit /b 1
.venv-windows\Scripts\python.exe -c "import tarfile; tarfile.open('.build-windows/pyatem-0.10.0.tar.gz', 'r:gz').extractall('.build-windows', filter='data')"
if errorlevel 1 exit /b 1
git apply --directory=.build-windows/pyatem-0.10.0 patches/pyatem-windows-msvc.patch
if errorlevel 1 exit /b 1
.venv-windows\Scripts\python.exe scripts\verify_pyatem_windows_patch.py .build-windows\pyatem-0.10.0
if errorlevel 1 exit /b 1

.venv-windows\Scripts\python.exe -m pip wheel --no-deps --wheel-dir .build-windows\wheelhouse .build-windows\pyatem-0.10.0
if errorlevel 1 exit /b 1
set "PYATEM_WHEEL="
for %%F in (.build-windows\wheelhouse\pyatem-0.10.0-*.whl) do set "PYATEM_WHEEL=%%F"
if not exist "%PYATEM_WHEEL%" (
  echo ERROR: A pyatem 0.10.0 wheel was not produced from the verified patched source.
  exit /b 1
)
.venv-windows\Scripts\python.exe -m pip install --no-deps "%PYATEM_WHEEL%"
if errorlevel 1 exit /b 1

.venv-windows\Scripts\python.exe src\build_info.py
if errorlevel 1 exit /b 1
.venv-windows\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --name ATEMGraphics --icon assets\icon\atem-graphics.ico --add-data "assets\icon;assets\icon" --paths src --collect-all webview --collect-all pythonnet --collect-all clr_loader src\windows_app.py
if errorlevel 1 exit /b 1

echo.
echo Build complete: dist\ATEMGraphics\ATEMGraphics.exe
echo Distribute the entire dist\ATEMGraphics folder, not only the EXE.
