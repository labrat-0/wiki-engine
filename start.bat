@echo off
REM Start the Wiki Engine: watches raw\ and builds the wiki as files arrive. Close this window to stop.
cd /d "%~dp0"
where py >nul 2>nul && (py -3 wiki.py watch) || (python wiki.py watch)
pause
