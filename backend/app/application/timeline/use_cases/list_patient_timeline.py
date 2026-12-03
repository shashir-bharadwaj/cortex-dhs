from typing import List

from app.core.errors.exceptions import ResourceNotFoundError
from app.domain.entities.timeline_event import TimelineEvent
from app.domain.repositories.timeline_repository import TimelineRepository


class ListPatientTimelineUseCase:
    """
    Use case for listing timeline events for a patient.

    Returns 404 for an unknown patient instead of a misleading empty list.
    """

    def __init__(self, timeline_repository: TimelineRepository, patient_repository):
        self.timeline_repository = timeline_repository
        self.patient_repository = patient_repository

    def execute(self, patient_id: int) -> List[TimelineEvent]:
        if not self.patient_repository.by_id(patient_id):
            raise ResourceNotFoundError(
                message="Patient not found.",
                meta={"patient_id": patient_id},
            )

        return self.timeline_repository.list_by_patient_id(patient_id)
