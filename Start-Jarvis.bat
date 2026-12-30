@echo off
cd /d "%~dp0"
echo Starting Jarvis... keep this window open (minimize it).
py -3 jarvis_helper.py %* || python jarvis_helper.py %*
pause
