from app.core.errors.exceptions import ResourceNotFoundError
from app.domain.entities.timeline_event import TimelineEvent
from app.domain.repositories.timeline_repository import TimelineRepository


class CreateTimelineEventUseCase:
    """
    Use case for creating a patient timeline event.

    Business rule: an event can only be created for an existing patient.
    """

    def __init__(self, timeline_repository: TimelineRepository, patient_repository):
        self.timeline_repository = timeline_repository
        self.patient_repository = patient_repository

    def execute(
        self,
        patient_id: int,
        event: str,
        type: str,
    ) -> TimelineEvent:
        if not self.patient_repository.by_id(patient_id):
            raise ResourceNotFoundError(
                message="Patient not found.",
                meta={"patient_id": patient_id},
            )

        timeline_event = TimelineEvent(
            id=None,
            patient_id=patient_id,
            event=event,
            type=type,
        )

        return self.timeline_repository.create(timeline_event)
