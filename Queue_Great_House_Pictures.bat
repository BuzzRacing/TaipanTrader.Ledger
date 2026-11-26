@echo off
rem Paints the Great House pictures for the Services card at home, all four sizes: the empty plot, the townhouse,
rem the mansion and the palace (Services > Great House, role background, 2 each). Clean, through the same checks as
rem every Taipan picture bat. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --count 3   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py services --subjects estate_0,estate_1,estate_2,estate_3 %*
echo.
pause
