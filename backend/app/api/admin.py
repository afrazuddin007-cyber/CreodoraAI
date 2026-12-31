from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from pymongo.database import Database

from app.api.deps import require_roles
from app.db.mongo import get_db
from app.services.audit import log_event
from app.services.users import (
    DuplicateUserError, create_user, valid_email,
)


router = APIRouter(prefix="/api/admin", tags=["Admin"])

PROJECTION = {"_id": 0, "password_hash": 0}


class UserCreate(BaseModel):
    email: str
    password: str = Field(min_length=10, max_length=72)
    role: Literal["admin", "issuer", "reviewer"]
    issuer_name: str | None = Field(default=None, max_length=200)


@router.post("/users", status_code=201)
def create_account(
    body: UserCreate,
    admin: dict = Depends(require_roles("admin")),
    db: Database = Depends(get_db),
):
    if not valid_email(body.email):
        raise HTTPException(status_code=422, detail="Invalid email address.")

    try:
        user = create_user(
            db,
            email=body.email,
            password=body.password,
            role=body.role,
            issuer_name=body.issuer_name,
        )
    except DuplicateUserError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    log_event(
        db, action="user.create", actor=admin, target=user["email"],
        details={"role": user["role"]},
    )

    return user


@router.get("/users")
def list_accounts(
    admin: dict = Depends(require_roles("admin")),
    db: Database = Depends(get_db),
):
    return list(db.users.find({}, PROJECTION).sort("created_at", 1))


@router.post("/users/{user_id}/deactivate")
def deactivate_account(
    user_id: str,
    admin: dict = Depends(require_roles("admin")),
    db: Database = Depends(get_db),
):
    if user_id == admin["user_id"]:
        raise HTTPException(
            status_code=400, detail="You cannot deactivate yourself."
        )

    user = db.users.find_one_and_update(
        {"user_id": user_id},
        {"$set": {"active": False}},
        projection=PROJECTION,
    )

    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")

    log_event(db, action="user.deactivate", actor=admin, target=user["email"])

    return {"user_id": user_id, "active": False}
