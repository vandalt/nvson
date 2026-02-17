import re

import requests
from bs4 import BeautifulSoup

NOUVEAUX_SONS_URL = (
    "https://ici.radio-canada.ca/ohdio/musique/emissions/8569/nouveaux-sons"
)


def get_total_pages(html: str) -> int | None:
    """Extract total number of pages from the paging info"""
    match = re.search(r"/ (\d+) pages?", html)
    return int(match.group(1)) if match else None


def extract_song_data(li_element):
    """Extract song data from a single li element"""
    song_data = {}
    spans = li_element.find_all("span")

    for span in spans:
        text = span.get_text(strip=True)
        if "h" in text and len(text) < 10 and text.count(":") <= 1:
            song_data["timestamp"] = text
        elif text.startswith("Titre :"):
            song_data["title"] = text.replace("Titre :", "").strip()
        elif text.startswith("Interprète(s) :"):
            song_data["artists"] = text.replace("Interprète(s) :", "").strip()
        elif text.startswith("Album :"):
            song_data["album"] = text.replace("Album :", "").strip()
        elif text.startswith("Compositeur(s) :"):
            song_data["composers"] = text.replace("Compositeur(s) :", "").strip()
        elif text.startswith("Maison de disque :"):
            song_data["label"] = text.replace("Maison de disque :", "").strip()

    return song_data if "title" in song_data else None


def find_all_songs(html: str) -> list[dict[str, str]]:
    """Find all songs in an episode page"""

    soup = BeautifulSoup(html, "html.parser")
    songs = []

    for li in soup.find_all("li"):
        song_data = extract_song_data(li)
        if song_data:
            songs.append(song_data)

    return songs


def parse_episodes(main_html: str) -> list[str]:
    links = re.findall(
        r'/ohdio/musique/emissions/nouveaux-sons/episodes/\d+/[^\s"\'<>]+',
        main_html,
    )
    links = [f"https://ici.radio-canada.ca{link}" for link in links]
    return sorted(links)


def fetch_episodes(
    max_pages: int | None = None, max_episodes: int | None = None
) -> list[str]:
    """Fetch episodes from all pages using pageNumber parameter"""

    # Get first page to determine total pages
    print("Fetching page 1...")
    response = requests.get(NOUVEAUX_SONS_URL)
    total_pages = get_total_pages(response.text)

    if total_pages:
        print(f"Total pages available: {total_pages}\n")
        if max_pages is None or max_pages > total_pages:
            max_pages = total_pages
    else:
        print("Could not determine total pages, using max_pages limit\n")
        if max_pages is None:
            max_pages = 10

    links = parse_episodes(response.text)
    for page_num in range(2, max_pages + 1):
        print(f"Fetching page {page_num}...")

        url = f"{NOUVEAUX_SONS_URL}?pageNumber={page_num}"
        response = requests.get(url)
        new_links = parse_episodes(response.text)

        if not new_links:
            print("  No episodes found. Stopping.")
            break

        links += new_links
        print(f"  Found {len(new_links)} new episodes")

        if max_episodes and len(links) >= max_episodes:
            break

    links = sorted(links)

    if max_episodes:
        links = links[:max_episodes]

    return links
