@echo off
pip install -r queen_server/requirements.txt
uvicorn queen_server.main:app --reload
