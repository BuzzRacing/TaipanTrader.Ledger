@echo off
rem Paints every Taipan Trader cast member in the five moods the game asks for: speaking, happy, angry, sly and idle
rem (Personas > name, filed under that mood). 44 people x 5 = 220 pictures, dressed, from each Cast card, the men as men.
rem Only what is missing is painted. Run on BIGBOX.
rem   Queue_Persona_Moods.bat --who bosun,pirate        just these people (officer_ = every Port Authority officer)
rem   Queue_Persona_Moods.bat --moods happy,angry       just these moods
rem   Queue_Persona_Moods.bat --count 2                 two of each        --dry  print the prompts only
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py moods %*
echo.
pause
