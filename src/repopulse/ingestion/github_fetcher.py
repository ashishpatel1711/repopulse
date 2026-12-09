import asyncio
import time

import httpx

from repopulse.core.base import BaseFetcher, FetchedFile
from repopulse.exceptions import FetchError, RateLimitError
from repopulse.logger import get_logger

logger = get_logger(__name__)


class GitHubFetcher(BaseFetcher):
    def __init__(
        self,
        owner: str,
        repo: str,
        branch: str = "main",
        max_concurrency: int = 3,
        timeout_seconds: float = 10.0,
    ) -> None:
        self.base_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}"
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self.timeout = httpx.Timeout(timeout_seconds)

    async def _fetch_single(self, client: httpx.AsyncClient, path: str) -> FetchedFile:
        url = f"{self.base_url}/{path.lstrip('/')}"
        async with self.semaphore:
            start = time.perf_counter()
            try:
                response = await client.get(url)
                elapsed_ms = round((time.perf_counter() - start) * 1000, 2)

                if response.status_code == 429:
                    raise RateLimitError(url, "Rate limit exceeded", status_code=429)
                if response.status_code != 200:
                    raise FetchError(
                        url,
                        f"Unexpected status: {response.reason_phrase}",
                        status_code=response.status_code,
                    )

                logger.info(
                    "file_fetched",
                    path=path,
                    status=response.status_code,
                    elapsed_ms=elapsed_ms,
                )
                return FetchedFile(path=path, content=response.text, source_url=url)

            except httpx.TimeoutException as exc:
                logger.error("fetch_timeout", path=path, url=url)
                raise FetchError(url, "Request timed out") from exc
            except httpx.HTTPError as exc:
                logger.error("fetch_http_error", path=path, error=str(exc))
                raise FetchError(url, str(exc)) from exc

    async def fetch_files(self, paths: list[str]) -> list[FetchedFile]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            tasks = [self._fetch_single(client, p) for p in paths]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        fetched: list[FetchedFile] = []
        for path, result in zip(paths, results, strict=True):
            if isinstance(result, BaseException):
                logger.warning("file_fetch_failed", path=path, error=str(result))
                continue
            fetched.append(result)

        return fetched
