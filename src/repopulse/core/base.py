from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FetchedFile:
    path: str
    content: str
    source_url: str


class BaseFetcher(ABC):
    @abstractmethod
    async def fetch_files(self, paths: list[str]) -> list[FetchedFile]:
        """Fetch multiple files concurrently."""
