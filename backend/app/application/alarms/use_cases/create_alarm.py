from datetime import datetime, timezone

from app.domain.entities.alarm import Alarm
from app.domain.repositories.alarm_repository import AlarmRepository


class CreateAlarmUseCase:
    """
    Use case for creating an alarm.
    """

    def __init__(self, alarm_repository: AlarmRepository):
        self.alarm_repository = alarm_repository

    def execute(
        self,
        patient_id: int,
        patient_name: str,
        bed_id: str,
        device: str,
        message: str,
        severity,
    ) -> Alarm:
        alarm = Alarm(
            id=None,
            timestamp=datetime.now(timezone.utc),
            patient_id=patient_id,
            patient_name=patient_name,
            bed_id=bed_id,
            device=device,
            message=message,
            severity=severity,
        )

        return self.alarm_repository.create(alarm)