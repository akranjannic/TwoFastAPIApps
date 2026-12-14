# Two FastAPI Applications

A project consisting of two independent FastAPI applications that communicate with each other using HTTP requests.

## Applications

### 1. User Service
- Port: 4000
- User management
- JWT authentication
- Password hashing
- Role-based authorization

### 2. Order Service
- Port: 3000
- Order management
- JWT token verification
- Role-based access control
- Communication with User Service using HTTPX

## Technologies Used

- Python
- FastAPI
- Uvicorn
- HTTPX
- PyJWT
- pwdlib
- Python-dotenv
- CORS Middleware

## Project Structure

```text
TwoFastAPIApps/
├── user_service/
│   └── main.py
├── order_service/
│   └── main.py
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup Instructions

### 1. Create a virtual environment

```powershell
python -m venv .venv
```

### 2. Activate the environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```text
JWT_SECRET_KEY=your_generated_secret
```

Use the same secure secret for both applications. Never upload `.env` to GitHub.

## Running the Applications

### User Service

```powershell
python -m uvicorn user_service.main:app --reload --port 4000
```

Swagger documentation:

http://127.0.0.1:4000/docs

### Order Service

Open another terminal:

```powershell
python -m uvicorn order_service.main:app --reload --port 3000
```

Swagger documentation:

http://127.0.0.1:3000/docs

## Security Features

- JWT-based authentication
- Password hashing
- Role-based authorization
- Protected APIs
- Secure service-to-service communication
- CORS configuration

## API Communication

Order Service communicates with User Service to verify user information before creating orders.

## Author

Alok Kumar Ranjan
