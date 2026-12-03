from app.core.errors.exceptions import ResourceNotFoundError
from app.domain.entities.alarm import Alarm
from app.domain.repositories.alarm_repository import AlarmRepository


class EscalateAlarmUseCase:
    """
    Use case for escalating an alarm to another role/person.
    """

    def __init__(self, alarm_repository: AlarmRepository):
        self.alarm_repository = alarm_repository

    def execute(
        self,
        alarm_id: int,
        escalated_by: str | None = None,
        escalate_to: str | None = None,
    ) -> Alarm:
        alarm = self.alarm_repository.by_id(alarm_id)

        if not alarm:
            raise ResourceNotFoundError(
                message="Alarm not found.",
                meta={"alarm_id": alarm_id},
            )

        alarm.escalated = True
        alarm.escalated_by = escalated_by
        alarm.escalate_to = escalate_to

        return self.alarm_repository.save(alarm)
