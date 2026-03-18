from dataclasses import dataclass, field


@dataclass(slots=True)
class HarvestConfig:
    targets: dict[str, list[str]]
    keywords: list[str]
    base_download_dir: str = "./downloads"
    request_delay_seconds: float = 1.0
    timeout_seconds: int = 30
    user_agent: str = (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
