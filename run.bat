@echo off
rem Usage: run.bat [input-file] [output-file]
set INPUT=%~1
set OUTPUT=%~2
if "%INPUT%"=="" set INPUT=%~dp0examples\network.yaml.src
if "%OUTPUT%"=="" set OUTPUT=result.yaml
python "%~dp0src\main.py" --output "%OUTPUT%" < "%INPUT%"
