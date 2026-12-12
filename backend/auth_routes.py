
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from auth import (
    register_user,
    authenticate_user,
    get_user
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


class UserCredentials(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)


@router.post("/register")
def register(credentials: UserCredentials):

    try:
        user = register_user(
            credentials.username,
            credentials.password
        )

        return {
            "message": "Registration successful",
            "user": user
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.post("/login")
def login(
    credentials: UserCredentials,
    request: Request
):

    user = authenticate_user(
        credentials.username,
        credentials.password
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    request.session.clear()
    request.session["user_id"] = user["id"]

    return {
        "message": "Login successful",
        "user": user
    }


def require_auth(request: Request):

    user_id = request.session.get("user_id")

    if not user_id:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    user = get_user(user_id)

    if not user:
        request.session.clear()

        raise HTTPException(
            status_code=401,
            detail="Invalid session"
        )

    return user


@router.get("/me")
def current_user(request: Request):

    return require_auth(request)


@router.post("/logout")
def logout(request: Request):

    request.session.clear()

    return {
        "message": "Logged out successfully"
    }
