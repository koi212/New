@echo off
cd /d C:\Users\Acer\DeskPilot
start "DeskPilot Server" cmd /k "npm run dev"
timeout /t 3 >nul
start "DeskPilot Bridge" cmd /k "python agent_bridge.py"
timeout /t 2 >nul
start "DeskPilot Agent" cmd /k "python deskpilot_agent.py"