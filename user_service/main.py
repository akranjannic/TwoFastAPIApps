
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from datetime import datetime, timedelta, UTC
from typing import Annotated
from jwt.exceptions import InvalidTokenError
import jwt
import os
from dotenv import load_dotenv
from pathlib import Path
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv()



# JWT Configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY environment variable is missing")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Password hashing
password_hash = PasswordHash.recommended()

# OAuth2 token reader
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)

# Initialize FastAPI
app = FastAPI(
    title="User Service API",
    description="User management and authentication",
    version="1.0.0"
)


# CORS Configuration

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"]
)


# Temporary user database
# Passwords are hashed, not stored as plain text.

users_db = {
    "alice": {
        "id": 1,
        "username": "alice",
        "name": "Alice",
        "email": "alice@gmail.com",
        "role": "admin",
        "hashed_password": password_hash.hash("alice123")
    },

    "bob": {
        "id": 2,
        "username": "bob",
        "name": "Bob",
        "email": "bob@gmail.com",
        "role": "user",
        "hashed_password": password_hash.hash("bob123")
    },

    "charlie": {
        "id": 3,
        "username": "charlie",
        "name": "Charlie",
        "email": "charlie@gmail.com",
        "role": "user",
        "hashed_password": password_hash.hash("charlie123")
    }
}


# Return public user information only
def public_user(user):
    return {
        "id": user["id"],
        "username": user["username"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"]
    }


# API 1: Home
@app.get("/")
def home():
    return {
        "message": "Welcome to User Service",
        "status": "Running",
        "port": 4000
    }


# API 3: Login and Generate JWT
@app.post("/auth/login")
def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()]
):

    user = users_db.get(form_data.username)

    if (
        user is None
        or not password_hash.verify(
            form_data.password,
            user["hashed_password"]
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Create JWT payload
    payload = {
        "sub": user["username"],
        "user_id": user["id"],
        "role": user["role"],
        "exp": datetime.now(UTC) + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )
    }

    # Generate signed token
    access_token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# Verify JWT and identify current user
def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)]
):

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        username = payload.get("sub")

        if username is None:
            raise credentials_exception

    except InvalidTokenError:
        raise credentials_exception

    user = users_db.get(username)

    if user is None:
        raise credentials_exception

    return user



# Check whether the logged-in user is an admin
def require_admin(
    current_user: Annotated[dict, Depends(get_current_user)]
):

    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )

    return current_user


# API: Get All Users (Admin Only)
@app.get("/users")
def get_users(
    admin_user: Annotated[dict, Depends(require_admin)]
):

    return [
        public_user(user)
        for user in users_db.values()
    ]


# API 4: Get Logged-in User
# This endpoint requires a valid JWT.
@app.get("/users/me")
def get_logged_in_user(
    current_user: Annotated[dict, Depends(get_current_user)]
):

    return public_user(current_user)


# API 5:

# Get User By ID
# Admin can access any user.
# Normal users can access only their own profile.

@app.get("/users/{user_id}")
def get_user(
    user_id: int,
    current_user: Annotated[dict, Depends(get_current_user)]
):

    target_user = None

    for user in users_db.values():
        if user["id"] == user_id:
            target_user = user
            break

    if target_user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if (
        current_user["role"] != "admin"
        and current_user["id"] != target_user["id"]
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot access another user's information"
        )

    return public_user(target_user)
