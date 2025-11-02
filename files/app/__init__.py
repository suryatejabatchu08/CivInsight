"""FastAPI application package entrypoint.

The real application and routes live in `app.main`. Import `app` here so
`from app import app` keeps working for `run_app.py`.
"""
from .main import app  # noqa: F401