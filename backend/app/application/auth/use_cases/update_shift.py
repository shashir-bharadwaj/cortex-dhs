from app.core.errors.exceptions import ResourceNotFoundError
from app.domain.entities.user import User


class UpdateShiftUseCase:
    """
    Update current user's working shift and unit.
    """

    def __init__(self, user_repository) -> None:
        self.user_repository = user_repository

    def execute(self, current_user, payload):
        # current_user is the slim AuthenticatedUser from the auth
        # dependency; load the full record so no profile fields are lost.
        existing = self.user_repository.by_id(current_user.id)

        if not existing:
            raise ResourceNotFoundError(
                message="User not found.",
                meta={"user_id": current_user.id},
            )

        updated_user = User(
            id=existing.id,
            user_id=existing.user_id,
            first_name=existing.first_name,
            last_name=existing.last_name,
            email=existing.email,
            password_hash=existing.password_hash,
            role_id=existing.role_id,
            role=existing.role,
            hospital_id=existing.hospital_id,
            unit_id=payload.unitId,
            shift=payload.shift,
            is_active=existing.is_active,
        )
        
        return self.user_repository.update(updated_user)
