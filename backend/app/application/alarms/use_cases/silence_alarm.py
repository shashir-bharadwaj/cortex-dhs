from datetime import datetime, timedelta, timezone

from app.core.errors.exceptions import BusinessRuleError, ResourceNotFoundError
from app.domain.entities.alarm import Alarm
from app.domain.repositories.alarm_repository import AlarmRepository


class SilenceAlarmUseCase:
    """
    Use case for silencing an alarm for a number of minutes.
    """

    def __init__(self, alarm_repository: AlarmRepository):
        self.alarm_repository = alarm_repository

    def execute(
        self,
        alarm_id: int,
        silenced_by: str | None = None,
        duration_minutes: int | None = None,
    ) -> Alarm:
        if duration_minutes is not None and duration_minutes <= 0:
            raise BusinessRuleError(
                message="Silence duration must be greater than zero minutes.",
                meta={"duration_minutes": duration_minutes},
            )

        alarm = self.alarm_repository.by_id(alarm_id)

        if not alarm:
            raise ResourceNotFoundError(
                message="Alarm not found.",
                meta={"alarm_id": alarm_id},
            )

        alarm.silenced = True
        alarm.silenced_by = silenced_by
        alarm.silence_until = (
            datetime.now(timezone.utc) + timedelta(minutes=duration_minutes)
            if duration_minutes
            else None
        )

        return self.alarm_repository.save(alarm)
