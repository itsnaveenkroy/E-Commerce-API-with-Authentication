import os
from dotenv import load_dotenv

load_dotenv()

config = {
    "SECRET": os.getenv("SECRET_KEY", "qwerty08"),
    "ALGORITHM": "HS256",
    "ACCESS_TOKEN_EXPIRE_MINUTES": 30
}