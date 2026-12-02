from datetime import datetime, timezone
from typing import Any

from fastapi.concurrency import run_in_threadpool

from app.core.websocket_manager import websocket_manager
from app.domain.entities.latest_vital import LatestVital
from app.domain.enums.websocket_event import WebSocketEventType


class IngestDeviceEventsUseCase:
    """
    Use case for ingesting canonical device events from the Edge SDK.

    Responsibilities:
    -----------------
    - Resolve external bed code to Cortex BedMaster.
    - Resolve active patient assigned to that bed.
    - Convert measurement events into historical Vital rows.
    - Upsert latest patient vital snapshot.
    - Broadcast live vital updates over WebSocket.
    - Convert alarm events into Alarm rows.
    - Broadcast live alarm updates over WebSocket.
    - Return ingestion summary.
    """

    METRIC_MAPPING = {
        "heart_rate": "hr",
        "hr": "hr",
        "spo2": "spo2",
        "oxygen_saturation": "spo2",
        "temperature": "temp",
        "temp": "temp",
        "respiratory_rate": "rr",
        "rr": "rr",
        "bp_systolic": "bp_sys",
        "systolic_bp": "bp_sys",
        "bp_diastolic": "bp_dia",
        "diastolic_bp": "bp_dia",
    }

    SEVERITY_MAPPING = {
        "critical": "Critical",
        "high": "Critical",
        "severe": "Critical",
        "fatal": "Critical",
        "warning": "Warning",
        "warn": "Warning",
        "medium": "Warning",
        "moderate": "Warning",
        "info": "Info",
        "informational": "Info",
        "low": "Info",
        "normal": "Info",
    }

    def __init__(
        self,
        bed_repository,
        patient_repository,
        vital_repository,
        latest_vital_repository,
        alarm_repository,
        session=None,
    ):
        self.bed_repository = bed_repository
        self.patient_repository = patient_repository
        self.vital_repository = vital_repository
        self.latest_vital_repository = latest_vital_repository
        self.alarm_repository = alarm_repository
        # Shared DB session of the repositories; used to roll back a failed
        # event so the rest of the batch can still be persisted.
        self.session = session

    async def execute(
        self,
        events: list[Any],
    ) -> dict:
        """
        Process a batch of device events from the Edge SDK.

        Persistence is synchronous SQLAlchemy work, so it runs in a worker
        thread (run_in_threadpool) to avoid blocking the async event loop —
        otherwise a high-frequency ingestion firehose stalls every other
        request (login, dashboard) for the duration of each batch. WebSocket
        broadcasts are collected during persistence and emitted afterwards
        on the event loop.
        """
        summary, messages = await run_in_threadpool(
            self._persist_batch,
            events,
        )

        for unit_id, payload in messages:
            try:
                await websocket_manager.broadcast_to_unit(
                    unit_id=unit_id,
                    message=payload,
                )
            except Exception:
                # Broadcasting is best-effort; never fail ingestion on it.
                pass

        return summary

    def _persist_batch(
        self,
        events: list[Any],
    ) -> tuple[dict, list]:
        """
        Synchronously persist a batch of events and collect the WebSocket
        messages to broadcast. Runs entirely off the event loop.
        """
        received = len(events)
        processed = 0
        vitals_created = 0
        alarms_created = 0
        failed = 0
        messages: list = []

        # Per-batch caches. A batch carries several metrics for each bed, so
        # resolve each bed/patient once instead of once per event, and carry
        # each patient's latest snapshot forward in memory instead of
        # re-reading it for every metric.
        bed_cache: dict = {}
        patient_cache: dict = {}
        self._snapshot_cache = {}

        for event in events:
            try:
                bed_code = event.source.bed_id

                if bed_code not in bed_cache:
                    bed_cache[bed_code] = self._resolve_bed(event)
                bed = bed_cache[bed_code]

                if not bed:
                    failed += 1
                    continue

                if bed.id not in patient_cache:
                    patient_cache[bed.id] = self._resolve_patient(bed)
                patient = patient_cache[bed.id]

                if not patient:
                    failed += 1
                    continue

                event_type = event.event_type.lower()

                if event_type == "measurement":
                    created, message = self._create_vital(
                        event=event,
                        patient=patient,
                        bed=bed,
                    )

                    if created:
                        processed += 1
                        vitals_created += 1
                        if message:
                            messages.append(message)
                    else:
                        failed += 1

                elif event_type == "alarm":
                    message = self._create_alarm(
                        event=event,
                        patient=patient,
                        bed=bed,
                    )

                    processed += 1
                    alarms_created += 1
                    if message:
                        messages.append(message)

                else:
                    failed += 1

            except Exception:
                failed += 1
                # A failed flush/commit leaves the session unusable; without a
                # rollback every later event in the batch would fail too.
                if self.session is not None:
                    self.session.rollback()
                # The snapshot cache may now be ahead of the database.
                self._snapshot_cache = {}

        summary = {
            "received": received,
            "processed": processed,
            "vitals_created": vitals_created,
            "alarms_created": alarms_created,
            "failed": failed,
        }

        return summary, messages

    def _resolve_bed(
        self,
        event,
    ):
        """
        Resolve external Edge SDK bed code like B1/B2
        to Cortex BedMaster.
        """
        return self.bed_repository.get_by_bed_id(
            event.source.bed_id
        )

    def _resolve_patient(
        self,
        bed,
    ):
        """
        Resolve the currently active patient assigned to the bed.
        """
        return self.patient_repository.get_active_by_bed_id(
            bed.id
        )

    def _create_vital(
        self,
        event,
        patient,
        bed,
    ) -> tuple[bool, tuple | None]:
        """
        Create a historical Vital row, update latest live snapshot, and
        return the (unit_id, payload) WebSocket message to broadcast.
        """
        if not event.metric:
            return False, None

        if not event.metric.code:
            return False, None

        metric_field = self.METRIC_MAPPING.get(
            event.metric.code.lower()
        )

        if not metric_field:
            return False, None

        recorded_at = self._resolve_timestamp(event)

        # Historical vitals table stores one partial row per measurement.
        vital_data = {
            "patient_id": patient.id,
            "hr": None,
            "bp_sys": None,
            "bp_dia": None,
            "spo2": None,
            "temp": None,
            "rr": None,
            "recorded_at": recorded_at,
        }

        vital_data[metric_field] = event.metric.value

        # Not committed here: the upsert below commits the vital row and the
        # snapshot together, so they can't disagree and each event costs
        # one commit instead of two.
        self.vital_repository.create_from_ingestion(
            vital_data,
            commit=False,
        )

        # Preserve previous snapshot values for metrics that are
        # not present in the current incoming measurement.
        snapshot_cache = getattr(self, "_snapshot_cache", {})
        if patient.id in snapshot_cache:
            existing_snapshot = snapshot_cache[patient.id]
        else:
            existing_snapshot = (
                self.latest_vital_repository.get_by_patient_id(
                    patient.id
                )
            )

        latest_vital = LatestVital(
            patient_id=patient.id,
            bed_id=patient.bed_id,
            device_id=None,
            hr=(
                event.metric.value
                if metric_field == "hr"
                else existing_snapshot.hr
                if existing_snapshot
                else None
            ),
            bp_sys=(
                event.metric.value
                if metric_field == "bp_sys"
                else existing_snapshot.bp_sys
                if existing_snapshot
                else None
            ),
            bp_dia=(
                event.metric.value
                if metric_field == "bp_dia"
                else existing_snapshot.bp_dia
                if existing_snapshot
                else None
            ),
            spo2=(
                event.metric.value
                if metric_field == "spo2"
                else existing_snapshot.spo2
                if existing_snapshot
                else None
            ),
            temp=(
                event.metric.value
                if metric_field == "temp"
                else existing_snapshot.temp
                if existing_snapshot
                else None
            ),
            rr=(
                event.metric.value
                if metric_field == "rr"
                else existing_snapshot.rr
                if existing_snapshot
                else None
            ),
            status="LIVE",
            recorded_at=recorded_at,
        )

        # Upsert latest snapshot before broadcasting so REST reads
        # and WebSocket clients remain consistent.
        self.latest_vital_repository.upsert(
            latest_vital
        )
        snapshot_cache[patient.id] = latest_vital

        message = (
            bed.icu_unit_id,
            {
                "type": WebSocketEventType.LIVE_VITAL_UPDATE,
                "patient_id": patient.id,
                "bed_id": patient.bed_id,
                "unit_id": bed.icu_unit_id,
                "metric": metric_field,
                "value": event.metric.value,
                "recorded_at": recorded_at.isoformat(),
                "snapshot": {
                    "hr": latest_vital.hr,
                    "bp_sys": latest_vital.bp_sys,
                    "bp_dia": latest_vital.bp_dia,
                    "spo2": latest_vital.spo2,
                    "temp": latest_vital.temp,
                    "rr": latest_vital.rr,
                    "status": latest_vital.status,
                },
            },
        )

        return True, message

    def _create_alarm(
        self,
        event,
        patient,
        bed,
    ) -> tuple | None:
        """
        Create an Alarm row from a canonical alarm event and return the
        (unit_id, payload) WebSocket message to broadcast.
        """
        alarm_data = {
            "timestamp": self._resolve_timestamp(event),
            "patient_id": patient.id,
            "patient_name": patient.name,
            "bed_id": bed.bed_id,
            "device": (
                event.source.device_type
                or event.source.device_id
                or "unknown_device"
            ),
            "message": (
                event.message
                or event.alarm
                or "Device alarm"
            ),
            "severity": self._normalize_alarm_severity(
                event.severity
            ),
            "acknowledged": False,
            "silenced": False,
            "escalated": False,
        }

        created_alarm = (
            self.alarm_repository.create_from_ingestion(
                alarm_data
            )
        )

        return (
            bed.icu_unit_id,
            {
                "type": WebSocketEventType.LIVE_ALARM_UPDATE,
                "unit_id": bed.icu_unit_id,
                "patient_id": patient.id,
                "patient_name": patient.name,
                "bed_id": bed.bed_id,
                "severity": alarm_data["severity"],
                "message": alarm_data["message"],
                "device": alarm_data["device"],
                "timestamp": alarm_data["timestamp"].isoformat(),
                "alarm_id": (
                    created_alarm.id
                    if created_alarm
                    else None
                ),
            },
        )

    def _normalize_alarm_severity(
        self,
        severity: str | None,
    ) -> str:
        """
        Normalize external Edge SDK/vendor severity
        into Cortex canonical AlarmSeverity values.
        """
        if not severity:
            return "Info"

        normalized = severity.strip().lower()

        return self.SEVERITY_MAPPING.get(
            normalized,
            "Info",
        )

    def _resolve_timestamp(
        self,
        event,
    ) -> datetime:
        """
        Resolve event timestamp using fallback order.
        """
        return (
            event.event_time
            or event.timestamp
            or datetime.now(timezone.utc)
        )