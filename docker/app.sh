#!/bin/bash

printenv

alembic upgrade head

python -m script.provider_models

gunicorn src.main:app --workers 2 --worker-class uvicorn.workers.UvicornWorker --bind=0.0.0.0:8064