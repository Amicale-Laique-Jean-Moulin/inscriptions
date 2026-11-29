# -- General
SHELL := /bin/bash

UV     = uv
MANAGE = $(UV) run python manage.py

default: help

## -- Development
bootstrap: .env install migrate superuser ## bootstrap the project for development
.PHONY: bootstrap

.env:
	cp .env.example .env
	sed -i "s|^SECRET_KEY=.*|SECRET_KEY=$$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')|" .env

install: ## install project dependencies
	$(UV) sync
.PHONY: install

run: ## run the development server
	$(MANAGE) runserver
.PHONY: run

migrate: ## apply database migrations
	$(MANAGE) migrate
.PHONY: migrate

makemigrations: ## create new database migrations
	$(MANAGE) makemigrations
.PHONY: makemigrations

superuser: ## create the admin/admin superuser (development only)
	-$(MANAGE) createsuperuser \
		--noinput --username admin --email admin@example.com
.PHONY: superuser

## -- Quality
test: ## run tests
	$(UV) run pytest
.PHONY: test

lint: lint-ruff-format lint-ruff-check lint-ty ## run all linters
.PHONY: lint

lint-ruff-format: ## check code formatting with ruff
	$(UV) run ruff format --check .
.PHONY: lint-ruff-format

lint-ruff-check: ## lint code with ruff
	$(UV) run ruff check .
.PHONY: lint-ruff-check

lint-ty: ## type check code with ty
	$(UV) run ty check
.PHONY: lint-ty

lint-ruff-fix: ## fix linting issues and format code with ruff
	$(UV) run ruff check --fix .
	$(UV) run ruff format .
.PHONY: lint-ruff-fix

## -- Misc
help: ## show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'
.PHONY: help
