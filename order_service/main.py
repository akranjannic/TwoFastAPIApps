
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Annotated
from dotenv import load_dotenv
from jwt.exceptions import InvalidTokenError
from pathlib import Path
from dotenv import load_dotenv
import httpx
import jwt
import os
from fastapi.middleware.cors import CORSMiddleware



BASE_DIR = Path(__file__).resolve().parent.parent
# Load shared environment variables
load_dotenv()

# JWT Configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY environment variable is missing")

ALGORITHM = "HS256"

# User Service URL
USER_SERVICE_URL = "http://127.0.0.1:4000"

# Bearer token security
bearer_scheme = HTTPBearer()

# Initialize application
app = FastAPI(
    title="Order Service API",
    description="Order management with JWT security",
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



# Temporary sample order data
orders = [
    {
        "id": 1,
        "user_id": 1,
        "product": "Laptop",
        "quantity": 1
    },
    {
        "id": 2,
        "user_id": 2,
        "product": "Keyboard",
        "quantity": 2
    }
]


# Request model
class OrderCreate(BaseModel):
    user_id: int
    product: str
    quantity: int = Field(gt=0)


# Verify JWT and identify current user
def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials,
        Depends(bearer_scheme)
    ]
):

    token = credentials.credentials

    credentials_exception = HTTPException(
        status_code=401,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

    except InvalidTokenError:
        raise credentials_exception

    username = payload.get("sub")
    user_id = payload.get("user_id")
    role = payload.get("role")

    if (
        not username
        or not isinstance(user_id, int)
        or role not in ["admin", "user"]
    ):
        raise credentials_exception

    return {
        "username": username,
        "user_id": user_id,
        "role": role,
        "access_token": token
    }


# API 1: Home
@app.get("/")
def home():

    return {
        "message": "Welcome to Order Service",
        "status": "Running",
        "port": 3000
    }


# API 2: Get Orders
# Admin gets all orders.
# Normal users get only their own orders.

@app.get("/orders")
def get_orders(
    current_user: Annotated[dict, Depends(get_current_user)]
):

    if current_user["role"] == "admin":
        return orders

    return [
        order for order in orders
        if order["user_id"] == current_user["user_id"]
    ]


# API 3: Get Order By ID
@app.get("/orders/{order_id}")
def get_order(
    order_id: int,
    current_user: Annotated[dict, Depends(get_current_user)]
):

    order = next(
        (item for item in orders if item["id"] == order_id),
        None
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if (
        current_user["role"] != "admin"
        and order["user_id"] != current_user["user_id"]
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot access another user's order"
        )

    return order


# API 4: Create Order
# Verify the user through Application 1.

@app.post("/orders", status_code=status.HTTP_201_CREATED)
async def create_order(
    order: OrderCreate,
    current_user: Annotated[dict, Depends(get_current_user)]
):

    # Normal users can create orders only for themselves.
    if (
        current_user["role"] != "admin"
        and order.user_id != current_user["user_id"]
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only create orders for your own account"
        )

    # Forward the same JWT to Application 1.
    headers = {
        "Authorization": f"Bearer {current_user['access_token']}"
    }

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:

            response = await client.get(
                f"{USER_SERVICE_URL}/users/{order.user_id}",
                headers=headers
            )

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="User Service request timed out"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="User Service is unavailable"
        )

    if response.status_code in [401, 403, 404]:
        raise HTTPException(
            status_code=response.status_code,
            detail=response.json().get("detail", "User verification failed")
        )

    if response.is_error:
        raise HTTPException(
            status_code=502,
            detail="User Service returned an error"
        )

    # User successfully verified
    verified_user = response.json()

    # Create order
    new_order = {
        "id": max((item["id"] for item in orders), default=0) + 1,
        "user_id": order.user_id,
        "product": order.product,
        "quantity": order.quantity
    }

    orders.append(new_order)

    return {
        "message": "Order created successfully",
        "verified_user": verified_user,
        "order": new_order
    }
