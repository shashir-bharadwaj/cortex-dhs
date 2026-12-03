from app.core.errors.exceptions import ResourceNotFoundError


class GetCurrentUserUseCase:
    """
    Return the full User record of the authenticated user.

    get_current_user() yields a slim AuthenticatedUser (ids, role,
    permissions) for authorization checks; profile fields such as name and
    shift live on the User entity, so load it from the repository.
    """

    def __init__(self, user_repository):
        self.user_repository = user_repository

    def execute(self, current_user):
        user = self.user_repository.by_id(current_user.id)

        if not user:
            raise ResourceNotFoundError(
                message="User not found.",
                meta={"user_id": current_user.id},
            )

        return user
