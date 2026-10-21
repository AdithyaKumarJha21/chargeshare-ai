from fastapi import APIRouter, Depends, HTTPException, status
from psycopg import sql

from app.auth import AuthenticatedUser, get_current_user
from app.db import get_db_connection
from app.schemas.profiles import ProfileRead, ProfileUpdate, RoleToggleRequest

router = APIRouter(prefix="/profiles", tags=["profiles"])

PROFILE_COLUMNS = "id, name, phone, is_host, is_driver, phone_verified, created_at, updated_at"


def _fetch_profile(connection, user_id: str) -> dict:
    profile = connection.execute(
        f"select {PROFILE_COLUMNS} from public.profiles where id = %s", (user_id,)
    ).fetchone()
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return profile


@router.get("/me", response_model=ProfileRead)
def get_my_profile(
    current_user: AuthenticatedUser = Depends(get_current_user),
    connection=Depends(get_db_connection),
) -> dict:
    return _fetch_profile(connection, current_user.user_id)


@router.patch("/me", response_model=ProfileRead)
def update_my_profile(
    update: ProfileUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    connection=Depends(get_db_connection),
) -> dict:
    values = update.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    assignments = sql.SQL(", ").join(
        sql.SQL("{} = %s").format(sql.Identifier(column)) for column in values
    )
    query = sql.SQL("""
        update public.profiles
        set {assignments}
        where id = %s
        returning {columns}
    """).format(assignments=assignments, columns=sql.SQL(PROFILE_COLUMNS))
    profile = connection.execute(query, (*values.values(), current_user.user_id)).fetchone()
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    connection.commit()
    return profile


@router.post("/me/roles", response_model=ProfileRead)
def toggle_my_role(
    request: RoleToggleRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    connection=Depends(get_db_connection),
) -> dict:
    profile = _fetch_profile(connection, current_user.user_id)
    is_host = profile["is_host"]
    is_driver = profile["is_driver"]

    if request.role == "is_host":
        is_host = not is_host
    else:
        is_driver = not is_driver

    if not is_host and not is_driver:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A profile must retain at least one role",
        )

    updated = connection.execute(
        f"""
        update public.profiles
        set is_host = %s, is_driver = %s
        where id = %s
        returning {PROFILE_COLUMNS}
        """,
        (is_host, is_driver, current_user.user_id),
    ).fetchone()
    connection.commit()
    return updated
