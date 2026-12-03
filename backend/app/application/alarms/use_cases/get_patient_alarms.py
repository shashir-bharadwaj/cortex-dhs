from typing import List

from app.domain.entities.alarm import Alarm
from app.domain.repositories.alarm_repository import AlarmRepository


class GetPatientAlarmsUseCase:
    """
    Use case for listing alarms for a patient.
    """

    def __init__(self, alarm_repository: AlarmRepository):
        self.alarm_repository = alarm_repository

    def execute(
        self,
        patient_id: int,
        acknowledged: bool | None = None,
    ) -> List[Alarm]:
        """
        Return the patient's alarms, newest first, optionally filtered by
        acknowledged state.
        """
        return self.alarm_repository.by_patient(
            patient_id,
            acknowledged=acknowledged,
        )