@echo off
set PATH=C:\ffmpeg-full_build\bin;%PATH%
cd C:\Users\USER\Documents\mp3-automaton
"C:\Users\USER\AppData\Local\Programs\Python\Python310\python.exe" app.py >> script_log.txt 2>&1

@REM "C:\Users\USER\AppData\Local\Programs\Python\Python310\python.exe" -m pip install pydub // use this script to install pydub properly