# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a
Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Bootstrap Django 6.1 project (Python 3.14) with an `inscriptions` app and a
  French home page
- Configure settings from environment variables with `django-environ`
  (PostgreSQL in production, SQLite fallback in development)
- Add development tooling: `uv`, `pytest`, `ruff`, `ty` and a `Makefile`
- Document alwaysdata deployment
- Add a custom user model identified by email address
- Add model factories (factory_boy) for tests and demo data
- Add domain models: disciplines, seasons, addresses, places, courses, persons
  and registrations
- Add payment models: orders, discounts and payments (several instalments and
  payment methods per order)
- Register all models in the admin

[unreleased]: https://github.com/Amicale-Laique-Jean-Moulin/inscriptions/commits/main
