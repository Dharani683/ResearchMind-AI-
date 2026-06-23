import logging

from fastapi import APIRouter, Depends, HTTPException, status
from postgrest.exceptions import APIError

from app.core.database import get_supabase
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.user import (
    LoginResponse,
    RegisterResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


def _format_user(user: dict) -> UserResponse:
    return UserResponse(
        id=str(user["id"]),
        name=user["name"],
        email=user["email"],
        role=user.get("role") or "student",
        created_at=str(user.get("created_at")) if user.get("created_at") else None,
    )


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register(user: UserRegister):
    logger.info("Registration attempt for email: %s", user.email)

    try:
        supabase = get_supabase()

        existing = (
            supabase.table("users")
            .select("id")
            .eq("email", user.email)
            .execute()
        )

        if existing.data:
            logger.warning("Registration blocked — email already exists: %s", user.email)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        # Validate password length explicitly
        if len(user.password) < 8 or len(user.password) > 64:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be between 8 and 64 characters long."
            )

        if len(user.password.encode("utf-8")) > 72:
            raise HTTPException(
                status_code=400,
                detail="Password must be 72 bytes or fewer"
            )

        logger.info("received email: %s", user.email)
        logger.info("password length: %d", len(user.password))
        logger.info("password byte length: %d", len(user.password.encode("utf-8")))
        logger.info("hashing started")
        hashed_password = hash_password(user.password)
        logger.info("hashing completed")

        result = (
            supabase.table("users")
            .insert(
                {
                    "name": user.name,
                    "email": user.email,
                    "password_hash": hashed_password,
                    "role": user.role
                }
            )
            .execute()
        )

        if not result.data:
            logger.error(
                "Supabase insert returned no data for email: %s — response: %s",
                user.email,
                result,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to register user — no data returned from database",
            )

        user_response = _format_user(result.data[0])
        logger.info("User registered successfully: id=%s email=%s", user_response.id, user_response.email)

        return RegisterResponse(
            message="User registered successfully",
            user=user_response,
        )

    except HTTPException:
        raise
    except APIError as exc:
        error_message = str(exc)
        logger.error(
            "Supabase API error during registration for email %s: %s",
            user.email,
            error_message,
        )
        if "PGRST205" in error_message or "Could not find the table" in error_message:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Database not ready: users table not found. "
                    "Run backend/supabase_schema.sql in the Supabase SQL Editor."
                ),
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error during registration: {error_message}",
        ) from exc
    except ValueError as exc:
        logger.error("Configuration error during registration: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception(
            "Unexpected error during registration for email %s: %s",
            user.email,
            exc,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed due to a server error. Check server logs for details.",
        ) from exc


@router.post("/login", response_model=LoginResponse)
def login(payload: UserLogin):
    logger.info("Login attempt for email: %s", payload.email)

    try:
        supabase = get_supabase()

        result = (
            supabase.table("users")
            .select("id, name, email, role, password_hash, created_at")
            .eq("email", payload.email)
            .execute()
        )

        if not result.data:
            logger.warning("Login failed — user not found: %s", payload.email)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        user_record = result.data[0]

        if not verify_password(payload.password, user_record["password_hash"]):
            logger.warning("Login failed — invalid password for: %s", payload.email)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        user = _format_user(user_record)
        access_token = create_access_token(user.id, user.email)
        logger.info("Login successful for user id=%s email=%s", user.id, user.email)

        return LoginResponse(
            access_token=access_token,
            token_type="bearer",
            user=user,
        )

    except HTTPException:
        raise
    except APIError as exc:
        logger.error(
            "Supabase API error during login for email %s: %s",
            payload.email,
            exc,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed due to a database error. Check server logs for details.",
        ) from exc
    except Exception as exc:
        logger.exception(
            "Unexpected error during login for email %s: %s",
            payload.email,
            exc,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed due to a server error. Check server logs for details.",
        ) from exc


@router.get("/me", response_model=UserResponse)
def get_me(current_user: dict = Depends(get_current_user)):
    return _format_user(current_user)
