import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from uuid import uuid4

from backend.errors import ServiceError, missing
from shared.api_models import ErrorDetail, JobStatusResponse
from shared.models import JobStatus

logger = logging.getLogger(__name__)
ACTIVE = {JobStatus.QUEUED, JobStatus.RUNNING}


class Jobs:
    def __init__(self, capacity: int, history: int):
        self.capacity = capacity
        self.history = history
        self._lock = Lock()
        self._records: dict[str, JobStatusResponse] = {}
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="optimization")

    def submit(self, persist_result: Callable[[], str]) -> str:
        with self._lock:
            if sum(record.status in ACTIVE for record in self._records.values()) >= self.capacity:
                raise ServiceError(503, "JOB_CAPACITY_REACHED", "Optimization queue is full.")
            if len(self._records) >= self.history:
                oldest = next(key for key, record in self._records.items() if record.status not in ACTIVE)
                del self._records[oldest]
            job_id = str(uuid4())
            self._records[job_id] = JobStatusResponse(job_id=job_id, status=JobStatus.QUEUED)
            try:
                self._executor.submit(self._run, job_id, persist_result)
            except RuntimeError as exc:
                del self._records[job_id]
                raise ServiceError(503, "JOB_SERVICE_UNAVAILABLE", "Optimization worker is shutting down.") from exc
            return job_id

    def get(self, job_id: str) -> JobStatusResponse:
        with self._lock:
            if job_id not in self._records:
                raise missing("Job")
            return self._records[job_id]

    def _run(self, job_id: str, persist_result: Callable[[], str]) -> None:
        with self._lock:
            self._records[job_id] = JobStatusResponse(job_id=job_id, status=JobStatus.RUNNING)
        try:
            solution_id = persist_result()
            result = JobStatusResponse(job_id=job_id, status=JobStatus.COMPLETED, solution_id=solution_id)
        except Exception:
            logger.exception("Optimization job %s failed", job_id)
            result = JobStatusResponse(
                job_id=job_id, status=JobStatus.FAILED,
                error=ErrorDetail(code="OPTIMIZATION_FAILED", message="Optimization could not be completed."),
            )
        with self._lock:
            self._records[job_id] = result

    def close(self) -> None:
        self._executor.shutdown(wait=True)
