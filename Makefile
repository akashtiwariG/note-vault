.PHONY: help dev run upgrade downgrade revision current history heads secret    
 
help:
	@echo Common NoteVault commands:     
	@echo   make install     Install deps with uv     
	@echo   make dev         Run FastAPI with reload     
	@echo   make run         Run FastAPI (no reload)     
	@echo   make upgrade     Apply migrations to head     
	@echo   make downgrade   Roll back ONE migration     
	@echo   make revision m="msg"  Autogenerate migration     
	@echo   make current     Show current DB revision     
	@echo   make history     Show migration history     
	@echo   make heads       Show migration heads     
	@echo   make secret      Generate a JWT secret  

install:
		uv sync

dev: 	
		uv run fastapi dev app/main.py  

run: 	
		uv run python -m app.main  

upgrade: 	
		uv run alembic upgrade head  

downgrade: 	
		uv run alembic downgrade -1

revision:
ifndef m
	$(error Usage: make revision m="Your message")
endif
	uv run alembic revision --autogenerate -m "$(m)" 

current:
		uv run alembic current

history:
		uv run alembic history

heads:
		uv run alembic heads

secret:     
		uv run python -c "import secrets; print(secrets.token_urlsafe(64))"




