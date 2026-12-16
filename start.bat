@echo off
cd /d "%~dp0"
set "VENV=%LOCALAPPDATA%\Class10SST\venv"
where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
if not exist "%VENV%\ready2" (
  echo First start: installing. This takes a few minutes.
  if not exist "%VENV%\Scripts\python.exe" %PY% -m venv "%VENV%" || goto fail
  "%VENV%\Scripts\python" -m pip install -q --disable-pip-version-check -r requirements.txt || goto fail
  "%VENV%\Scripts\python" -m pip install -q --disable-pip-version-check -r requirements-scans.txt || echo The scan reader did not install. Papers with real text will still work.
  "%VENV%\Scripts\python" -m pip install -q --disable-pip-version-check --no-deps "rapidocr>=3.0" || echo The scan reader did not install. Papers with real text will still work.
  echo ok> "%VENV%\ready2"
)
"%VENV%\Scripts\python" app.py
pause
exit /b
:fail
echo.
echo Setup failed. Check that Python 3.10 or newer is installed from python.org and that you are online.
pause
