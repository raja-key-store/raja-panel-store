# RAJA KEY STORE

A digital products and key store powered by Flask and MongoDB.

## Requirements
- Python
- MongoDB
- Flask
- Gunicorn

## Run locally
```bash
pip install -r requirements.txt
gunicorn --bind 0.0.0.0:8000 app_mongodb:app

```

Never commit your .env file or private API credentials.
