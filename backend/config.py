from dataclasses import dataclass
from os import getenv
from pathlib import Path
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Settings:
    database_path: Path = Path("parallel-world.db")
    frontend_origin: str = "http://localhost:5173"
    job_capacity: int = 8
    job_history: int = 64

    def __post_init__(self) -> None:
        origin = urlsplit(self.frontend_origin)
        if (
            origin.scheme not in {"http", "https"} or not origin.hostname
            or origin.username or origin.password or origin.path or origin.query or origin.fragment
            or "*" in self.frontend_origin
        ):
            raise ValueError("Frontend origin must be a single HTTP(S) origin")
        if not 1 <= self.job_capacity <= self.job_history:
            raise ValueError("Job history must be at least as large as the positive queue capacity")

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_path=Path(getenv("PARALLEL_WORLD_DB_PATH", "parallel-world.db")),
            frontend_origin=getenv("PARALLEL_WORLD_FRONTEND_ORIGIN", "http://localhost:5173"),
            job_capacity=int(getenv("PARALLEL_WORLD_JOB_CAPACITY", "8")),
            job_history=int(getenv("PARALLEL_WORLD_JOB_HISTORY", "64")),
        )
