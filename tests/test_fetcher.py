import pytest
import requests
from pathlib import Path

from bs4 import BeautifulSoup
from nvson import fetcher


TEST_DATA_DIR = Path(__file__).parent / "data"


def has_network():
    try:
        requests.get("https://www.google.com", timeout=3)
        return True
    except Exception:
        return False


@pytest.fixture
def main_html():
    with open(TEST_DATA_DIR / "main_page.html") as f:
        html = f.read()
    return html


@pytest.fixture
def episode_html():
    with open(TEST_DATA_DIR / "episode_1095691_9_fevrier_2016_page.html") as f:
        html = f.read()
    return html


@pytest.fixture
def li_html():
    with open(TEST_DATA_DIR / "example_li.html") as f:
        html = f.read()
    return html


@pytest.fixture
def expected_first_song():
    return {
        "timestamp": "15 h 00",
        "title": "DES MYTHOS",
        "artists": "THÉODORA",
        "album": "DES MYTHOS - SINGLE",
        "composers": "ANOOP D’SOUZA, DECS, THÉODORA",
        "label": "BOSS LADY",
    }


def test_get_total_pages(main_html):
    n = fetcher.get_total_pages(main_html)
    assert isinstance(n, int)
    assert n == 44

    assert fetcher.get_total_pages("") is None


def test_parse_episodes(main_html):
    expected_episodes = [
        "https://ici.radio-canada.ca/ohdio/musique/emissions/nouveaux-sons/episodes/1095691/lundi-9-fevrier-2026",
        "https://ici.radio-canada.ca/ohdio/musique/emissions/nouveaux-sons/episodes/1095704/mardi-10-fevrier-2026",
        "https://ici.radio-canada.ca/ohdio/musique/emissions/nouveaux-sons/episodes/1095718/mercredi-11-fevrier-2026",
        "https://ici.radio-canada.ca/ohdio/musique/emissions/nouveaux-sons/episodes/1095734/jeudi-12-fevrier-2026",
        "https://ici.radio-canada.ca/ohdio/musique/emissions/nouveaux-sons/episodes/1095761/vendredi-13-fevrier-2026",
    ]
    episodes = fetcher.parse_episodes(main_html)

    assert episodes == expected_episodes


def test_find_all_songs(episode_html, expected_first_song):
    songs = fetcher.find_all_songs(episode_html)

    assert isinstance(songs, list)
    assert len(songs) == 42
    assert all(isinstance(songs[i], dict) for i in range(len(songs)))
    assert songs[0] == expected_first_song


def test_extract_song_data(li_html, expected_first_song):
    soup = BeautifulSoup(li_html, "html.parser")
    li_element = soup.find_all("li")[0]
    song = fetcher.extract_song_data(li_element)
    assert song == expected_first_song


@pytest.mark.skipif(not has_network(), reason="requires network connection")
def test_fetch_episodes():
    response = requests.get(fetcher.NOUVEAUX_SONS_URL)

    ep_per_page = 5

    # There should be a lot of episodes by default
    episodes = fetcher.fetch_episodes()
    total_pages = fetcher.get_total_pages(response.text)
    assert (total_pages - 1) * ep_per_page < len(episodes) <= total_pages * ep_per_page

    # First page should have 5 episodes
    episodes = fetcher.fetch_episodes(max_pages=1)
    assert len(episodes) == ep_per_page

    # Check that we can recover number of episodes that splits pages
    episodes = fetcher.fetch_episodes(max_episodes=12)
    assert len(episodes) == 12
