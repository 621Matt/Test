import jwt
import os
import secrets
from dotenv import load_dotenv
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timedelta, timezone

load_dotenv()
security = HTTPBearer()
# key = os.environ.get('KEY')  # Key is in your .env file

def key_handler():
    current_key = os.environ.get('KEY')
    if current_key:
        return current_key
    
    if os.path.exists('.env'):
        with open('.env', 'r') as f:
            for line in f:
                if line.strip().startswith('KEY='):
                    extracted_key = line.strip().split('KEY=', 1)[1]
                    os.environ['KEY'] = extracted_key
                    return extracted_key
    
    secret_key = secrets.token_hex(32)
    env_line = f"\nKEY={secret_key}\n"
    
    try:
        with open('.env', 'a') as f:
            f.write(env_line)

        os.environ['KEY'] = secret_key
        return secret_key
    except (IOError, OSError) as error:
        print("Unable to create key")
        return None


def create_token(payload):
    token_payload = {
        **payload,
        'exp': datetime.now(timezone.utc) + timedelta(hours=1)
    }
    key = key_handler()
    if key:
        return jwt.encode(token_payload, key, algorithm='HS256')
    else:
        return None


def validate_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    key = key_handler()
    try:
        payload = jwt.decode(token, key, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Token has expired')
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token')