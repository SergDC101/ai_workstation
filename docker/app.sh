#!/bin/bash

printenv

alembic upgrade head

python -m script.provider_models

gunicorn src.main:app --bind=0.0.0.0:8064