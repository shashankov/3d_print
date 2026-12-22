@echo off
title STL Viewer Server (3d_print)
set "ROOT=%~dp0"
if exist "%ROOT%.venv\Scripts\python.exe" (
    "%ROOT%.venv\Scripts\python.exe" "%ROOT%open_stl_viewer.py" %*
) else (
    python "%ROOT%open_stl_viewer.py" %*
)
