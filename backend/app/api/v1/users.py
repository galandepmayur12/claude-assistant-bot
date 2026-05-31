from fastapi import APIRouter, Depends

from app.api.deps import DbSession, get_current_user
from app.core.security import create_access_token
from app.models.orm import UserORM
from app.models.schemas import TokenResponse, UserRegisterRequest, UserResponse
from app.repositories.user_repository import UserRepository

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/register", response_model=TokenResponse)
async def register(body: UserRegisterRequest, db: DbSession):
    repo = UserRepository(db)
    existing = await repo.get_by_email(body.email)
    if existing:
        token = create_access_token(existing.id, {"role": existing.role})
        return TokenResponse(
            access_token=token,
            user=UserResponse.model_validate(existing),
        )
    user = await repo.create(name=body.name, email=body.email, role="guest")
    token = create_access_token(user.id, {"role": user.role})
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse)
async def me(user: UserORM = Depends(get_current_user)):
    return UserResponse.model_validate(user)
