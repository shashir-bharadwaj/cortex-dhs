from datetime import datetime, timezone

from app.core.errors.exceptions import ResourceNotFoundError
from app.domain.entities.vital import Vital
from app.domain.repositories.vital_repository import VitalRepository


class CreateVitalUseCase:
    """
    Use case for creating a vital record.

    Business rule: a vital can only be recorded for an existing patient.
    """

    def __init__(self, vital_repository: VitalRepository, patient_repository):
        self.vital_repository = vital_repository
        self.patient_repository = patient_repository

    def execute(
        self,
        patient_id: int,
        hr: float | None = None,
        bp_sys: float | None = None,
        bp_dia: float | None = None,
        spo2: float | None = None,
        temp: float | None = None,
        rr: float | None = None,
        recorded_at: datetime | None = None,
    ) -> Vital:
        if not self.patient_repository.by_id(patient_id):
            raise ResourceNotFoundError(
                message="Patient not found.",
                meta={"patient_id": patient_id},
            )

        vital = Vital(
            patient_id=patient_id,
            hr=hr,
            bp_sys=bp_sys,
            bp_dia=bp_dia,
            spo2=spo2,
            temp=temp,
            rr=rr,
            recorded_at=recorded_at or datetime.now(timezone.utc),
        )

        return self.vital_repository.create(vital)
