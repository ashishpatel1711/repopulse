import httpx
import pytest
import respx

from repopulse.ingestion.github_fetcher import GitHubFetcher


@pytest.fixture
def fetcher() -> GitHubFetcher:
    return GitHubFetcher(owner="test-owner", repo="test-repo", max_concurrency=2)


@respx.mock
async def test_fetch_files_success(fetcher: GitHubFetcher) -> None:
    respx.get(
        "https://raw.githubusercontent.com/test-owner/test-repo/main/README.md"
    ).mock(return_value=httpx.Response(200, text="# Hello RepoPulse"))

    files = await fetcher.fetch_files(["README.md"])

    assert len(files) == 1
    assert files[0].path == "README.md"
    assert files[0].content == "# Hello RepoPulse"


@respx.mock
async def test_fetch_files_isolates_404_and_429(fetcher: GitHubFetcher) -> None:
    base = "https://raw.githubusercontent.com/test-owner/test-repo/main"
    respx.get(f"{base}/good.py").mock(return_value=httpx.Response(200, text="x = 1"))
    respx.get(f"{base}/missing.py").mock(return_value=httpx.Response(404))
    respx.get(f"{base}/limited.py").mock(return_value=httpx.Response(429))

    files = await fetcher.fetch_files(["good.py", "missing.py", "limited.py"])

    assert len(files) == 1
    assert files[0].path == "good.py"


@respx.mock
async def test_fetch_files_handles_timeout(fetcher: GitHubFetcher) -> None:
    respx.get(
        "https://raw.githubusercontent.com/test-owner/test-repo/main/slow.py"
    ).mock(side_effect=httpx.ReadTimeout("Timed out"))

    files = await fetcher.fetch_files(["slow.py"])

    assert files == []
