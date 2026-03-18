import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from tqdm import tqdm

from .config import HarvestConfig


@dataclass(slots=True)
class PaperRecord:
    title: str
    pdf_url: str


def _get_soup(url: str, config: HarvestConfig) -> BeautifulSoup | None:
    try:
        response = requests.get(
            url,
            headers={"User-Agent": config.user_agent},
            timeout=config.timeout_seconds,
        )
        response.raise_for_status()
        return BeautifulSoup(response.content, "html.parser")
    except requests.RequestException:
        return None


def _sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[\s/\\:*?"<>|]+', "_", name.strip().rstrip("."))
    return cleaned[:120] or "paper"


def _download_pdf(pdf_url: str, folder_path: Path, title: str, config: HarvestConfig) -> bool:
    folder_path.mkdir(parents=True, exist_ok=True)
    filepath = folder_path / f"{_sanitize_filename(title)}.pdf"
    if filepath.exists():
        return True

    try:
        response = requests.get(
            pdf_url,
            headers={"User-Agent": config.user_agent},
            stream=True,
            timeout=max(config.timeout_seconds, 60),
        )
        response.raise_for_status()
        total_size = int(response.headers.get("content-length", 0))
        with filepath.open("wb") as file_handle, tqdm(
            desc=f"Downloading {filepath.name[:30]}",
            total=total_size,
            unit="iB",
            unit_scale=True,
            unit_divisor=1024,
            leave=False,
        ) as progress:
            for chunk in response.iter_content(chunk_size=8192):
                if not chunk:
                    continue
                size = file_handle.write(chunk)
                progress.update(size)
        return True
    except requests.RequestException:
        if filepath.exists():
            filepath.unlink()
        return False


def _filter_and_download(records: list[PaperRecord], target_folder: Path, config: HarvestConfig) -> int:
    matched = 0
    keywords_lower = [keyword.lower() for keyword in config.keywords]

    for record in records:
        lower_title = record.title.lower()
        matched_keyword = next((kw for kw in keywords_lower if kw in lower_title), None)
        if not matched_keyword:
            continue

        keyword_folder = target_folder / _sanitize_filename(matched_keyword)
        if _download_pdf(record.pdf_url, keyword_folder, record.title, config):
            matched += 1
        time.sleep(config.request_delay_seconds)

    return matched


def _handle_openreview(conference: str, year: str, target_folder: Path, config: HarvestConfig) -> int:
    api_url = "https://api2.openreview.net/notes"
    venue_id = f"{conference.upper()}.cc/{year}/Conference"
    if conference.lower() == "neurips":
        venue_id = f"NeurIPS.cc/{year}/Conference"

    offset = 0
    limit = 1000
    total_downloaded = 0

    while True:
        params = {"content.venueid": venue_id, "limit": limit, "offset": offset}
        try:
            response = requests.get(api_url, params=params, timeout=config.timeout_seconds)
            response.raise_for_status()
            notes = response.json().get("notes", [])
            if not notes and offset == 0:
                params["content.venueid"] = f"{venue_id}/Accepted"
                response = requests.get(api_url, params=params, timeout=config.timeout_seconds)
                response.raise_for_status()
                notes = response.json().get("notes", [])
            if not notes:
                break
        except requests.RequestException:
            break

        formatted = []
        for note in notes:
            content = note.get("content", {})
            title = ""
            if "title" in content:
                title = content["title"].get("value", "")
            if title:
                formatted.append(
                    PaperRecord(title=title, pdf_url=f"https://openreview.net/pdf?id={note['id']}")
                )
        total_downloaded += _filter_and_download(formatted, target_folder, config)
        offset += limit
    return total_downloaded


def _handle_acl_family(conference: str, year: str, target_folder: Path, config: HarvestConfig) -> int:
    base_url = "https://aclanthology.org/"
    volume_urls = [
        urljoin(base_url, f"volumes/{year}.{conference}-long/"),
        urljoin(base_url, f"volumes/{year}.{conference}-1/"),
        urljoin(base_url, f"events/{conference}-{year}/"),
        urljoin(base_url, f"volumes/{conference}-{year}/"),
    ]

    soup = None
    for url in volume_urls:
        candidate = _get_soup(url, config)
        if candidate and "404 Not Found" not in candidate.get_text() and candidate.find("p", class_="d-sm-flex"):
            soup = candidate
            break
    if not soup:
        return 0

    page_title = soup.find("h2", id="title")
    if page_title and "findings" in page_title.get_text().lower():
        return 0

    paper_records = []
    for tag in soup.find_all("p", class_=lambda c: c and "d-sm-flex" in c):
        pdf_tag = tag.find("a", class_="badge-primary", href=re.compile(r"\.pdf$"))
        title_container = tag.find("strong")
        title_tag = title_container.find("a") if title_container else None
        if pdf_tag and title_tag:
            pdf_url = pdf_tag["href"]
            if not urlparse(pdf_url).scheme:
                pdf_url = urljoin(base_url, pdf_url)
            paper_records.append(PaperRecord(title=title_tag.text.strip(), pdf_url=pdf_url))
    return _filter_and_download(paper_records, target_folder, config)


def _handle_pmlr(conference: str, year: str, target_folder: Path, config: HarvestConfig) -> int:
    search_url = f"https://proceedings.mlr.press/search?q={conference}+{year}"
    search_soup = _get_soup(search_url, config)
    if not search_soup:
        return 0

    proceedings_link = search_soup.find(
        "a", href=lambda href: href and f"/{year}" in href and conference in href.lower()
    )
    if not proceedings_link:
        return 0

    base_url = urljoin("https://proceedings.mlr.press", proceedings_link["href"])
    soup = _get_soup(base_url, config)
    if not soup:
        return 0

    paper_records = []
    for tag in soup.find_all("div", class_="paper"):
        title_tag = tag.find("p", class_="title")
        pdf_tag = tag.find("a", href=lambda href: href and href.endswith(".pdf"))
        if title_tag and pdf_tag:
            paper_records.append(PaperRecord(title=title_tag.text.strip(), pdf_url=pdf_tag["href"]))
    return _filter_and_download(paper_records, target_folder, config)


def _handle_aaai(year: str, target_folder: Path, config: HarvestConfig) -> int:
    base_url = f"https://www.aaai.org/Library/AAAI/{year}/"
    soup = _get_soup(base_url, config)
    if not soup:
        return 0

    content_div = soup.find("div", id="content")
    if not content_div:
        return 0

    paper_records = []
    for tag in content_div.find_all("p", class_="left"):
        link_tag = tag.find("a", href=re.compile(r"/paper/view/\d+"))
        if link_tag:
            title = link_tag.text.strip()
            paper_id = link_tag["href"].split("/")[-1]
            pdf_url = urljoin(base_url, f"paper/view/{paper_id}/{paper_id}")
            paper_records.append(PaperRecord(title=title, pdf_url=pdf_url))
    return _filter_and_download(paper_records, target_folder, config)


def _handle_neurips(year: str, target_folder: Path, config: HarvestConfig) -> int:
    base_url = f"https://proceedings.neurips.cc/paper_files/paper/{year}"
    soup = _get_soup(base_url, config)
    if not soup:
        return 0

    container = soup.find("div", class_="container-fluid")
    if not container:
        return 0

    paper_records = []
    for tag in container.find_all("li"):
        link_tag = tag.find("a")
        if not link_tag:
            continue
        title = link_tag.text.strip()
        paper_page_url = urljoin(f"{base_url}/", link_tag["href"])
        paper_soup = _get_soup(paper_page_url, config)
        if not paper_soup:
            continue
        pdf_link_tag = paper_soup.find("a", href=lambda href: href and href.endswith(".pdf"))
        if pdf_link_tag:
            pdf_url = urljoin(paper_page_url, pdf_link_tag["href"])
            paper_records.append(PaperRecord(title=title, pdf_url=pdf_url))
    return _filter_and_download(paper_records, target_folder, config)


def harvest_papers(config: HarvestConfig) -> dict[str, int]:
    handler_map = {
        "acl": lambda year, path: _handle_acl_family("acl", year, path, config),
        "emnlp": lambda year, path: _handle_acl_family("emnlp", year, path, config),
        "naacl": lambda year, path: _handle_acl_family("naacl", year, path, config),
        "coling": lambda year, path: _handle_acl_family("coling", year, path, config),
        "eacl": lambda year, path: _handle_acl_family("eacl", year, path, config),
        "aacl": lambda year, path: _handle_acl_family("aacl", year, path, config),
        "aaai": lambda year, path: _handle_aaai(year, path, config),
        "icml": lambda year, path: _handle_pmlr("icml", year, path, config),
        "iclr": lambda year, path: _handle_openreview("iclr", year, path, config),
        "neurips": lambda year, path: _handle_neurips(year, path, config),
    }

    results: dict[str, int] = {}
    base_dir = Path(config.base_download_dir)
    base_dir.mkdir(parents=True, exist_ok=True)

    for conference, years in config.targets.items():
        conference_key = conference.lower()
        handler = handler_map.get(conference_key)
        if not handler:
            results[conference_key] = 0
            continue
        for year in years:
            target_path = base_dir / conference_key.upper() / year
            target_path.mkdir(parents=True, exist_ok=True)
            downloaded = handler(year, target_path)
            results[f"{conference_key}-{year}"] = downloaded
    return results
