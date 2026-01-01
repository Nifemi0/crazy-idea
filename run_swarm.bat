@echo off
start "Worker 1" cmd /k ".\run_worker.bat"
timeout /t 2
start "Worker 2" cmd /k ".\run_worker.bat"
timeout /t 2
start "Worker 3" cmd /k ".\run_worker.bat"
echo Swarm Launched!
