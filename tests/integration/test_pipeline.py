from pathlib import Path

import httpx
import respx

from repopulse.ingestion.github_fetcher import GitHubFetcher


@respx.mock
async def test_fetch_and_save_to_disk(tmp_path: Path) -> None:
    base = "https://raw.githubusercontent.com/demo/app/main"
    respx.get(f"{base}/main.py").mock(
        return_value=httpx.Response(200, text="print('ok')")
    )

    fetcher = GitHubFetcher(owner="demo", repo="app")
    files = await fetcher.fetch_files(["main.py"])

    for f in files:
        out_file = tmp_path / f.path
        out_file.write_text(f.content, encoding="utf-8")

    saved = tmp_path / "main.py"
    assert saved.exists()
    assert saved.read_text(encoding="utf-8") == "print('ok')"
