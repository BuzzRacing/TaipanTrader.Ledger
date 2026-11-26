@echo off
rem Paints the VOYAGE CERTIFICATE's own pictures, all wide 16:9 and clean:
rem   backdrops  each port, calm and dark in the middle where the words go         (tag cert-backdrop)
rem   Mayor      the Mayor in the LEFT third at the harbour-office window of each port (tag cert-left)
rem   speakers   Powder, Li Yue, Madam Shek, Madam Wu, Mrs. Marlowe, Madame Anahit and every Port Authority
rem              officer in the RIGHT third of the frame                             (tag cert-right)
rem 36 pictures, tagged certificate. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --ports hongkong   or   --who bosun,pirate   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py certificate %*
echo.
pause
