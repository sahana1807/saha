.PHONY: setup lab backend frontend test

setup:
	bash scripts/setup_wsl.sh

lab:
	bash lab/start_lab.sh 8000

backend:
	cd backend && . .venv/bin/activate && uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload

frontend:
	cd frontend && npm run dev

test:
	cd backend && python3 -m unittest discover -s tests -v
