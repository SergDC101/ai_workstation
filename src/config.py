from dotenv import load_dotenv
import os



load_dotenv()

YANDEX_URL = os.getenv("YANDEX_URL")
YANDEX_API_KEY = os.getenv("YANDEX_API_KEY")
YANDEX_PROJECT_ID = os.getenv("YANDEX_PROJECT_ID")

# REGCLOUD_URL = os.getenv("REGCLOUD_URL")
# REGCLOUD_API_KEY = os.getenv("REGCLOUD_API_KEY")

OLLAMA_URL= ""

DB_HOST = os.environ.get("DB_HOST")
DB_PORT = os.environ.get("DB_PORT")
DB_NAME = os.environ.get("DB_NAME")
DB_USER = os.environ.get("DB_USER")
DB_PASS = os.environ.get("DB_PASS")

QDRANT_HOST = os.environ.get("QDRANT_HOST")
QDRANT_PORT = os.environ.get("QDRANT_PORT")

SECRET_AUTH = os.environ.get("SECRET_AUTH")