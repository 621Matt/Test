import jwt
import os
from dotenv import load_dotenv
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timedelta, timezone

load_dotenv()
security = HTTPBearer()
key = os.environ.get('KEY')  # Key is in your .env file

def create_token(payload):
    token_payload = {
        **payload,
        'exp': datetime.now(timezone.utc) + timedelta(hours=1)
    }

    return jwt.encode(token_payload, key, algorithm='HS256')

def validate_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, key, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Token has expired')
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token')