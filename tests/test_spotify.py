import os
import pytest
import yaml
from nvson.spotify import SpotifyManager

from spotipy import Spotify
from spotipy.oauth2 import SpotifyOAuth, SpotifyClientCredentials


@pytest.fixture
def config():
    with open("config/spot.yaml") as f:
        config = yaml.safe_load(f)
    return config


@pytest.fixture
def example_song_data():
    return {
        "timestamp": "15 h 00",
        "title": "DES MYTHOS",
        "artists": "THÉODORA",
        "album": "DES MYTHOS - SINGLE",
        "composers": "ANOOP D’SOUZA, DECS, THÉODORA",
        "label": "BOSS LADY",
    }


@pytest.fixture
def example_song_out():
    return {
        "spotify_id": "2Gysuuhf0SEoIsEiRuLVcY",
        "spotify_uri": "spotify:track:2Gysuuhf0SEoIsEiRuLVcY",
        "spotify_url": "https://open.spotify.com/track/2Gysuuhf0SEoIsEiRuLVcY",
        "name": "Des mythos",
        "artists": ["Theodora"],
        "album": "Des mythos",
        "popularity": 71,
    }


@pytest.fixture
def spotify_manager(config):
    return SpotifyManager(config)


def test_spotify_init(config):
    spot = SpotifyManager(config)
    assert isinstance(spot.client, Spotify)
    assert isinstance(spot.client.client_credentials_manager, SpotifyClientCredentials)
    assert isinstance(spot.client.auth_manager, SpotifyClientCredentials)


@pytest.mark.skipif(
    not os.path.exists(".cache"),
    reason="OAuth cache not found - authenticate once first",
)
def test_spotify_oauth_init(config):
    """Test OAuth initialization - requires prior authentication to have .cache file"""
    spot = SpotifyManager(config, use_oauth=True)
    # Verify we can make an authenticated call
    user = spot.client.current_user()
    assert user is not None
    assert "id" in user
    assert spot.client.client_credentials_manager is None
    assert isinstance(spot.client.auth_manager, SpotifyOAuth)


def test_search_song(spotify_manager, example_song_data, example_song_out):
    # Test valid song
    spot_song = spotify_manager.search_song(example_song_data)
    assert spot_song == example_song_out

    # Test invalid song
    spot_song = spotify_manager.search_song({})
    assert spot_song is None


def test_search_songs(spotify_manager, example_song_data, example_song_out):
    spot_songs = spotify_manager.search_songs([example_song_data, {}])

    assert len(spot_songs) == 2

    spot_songs[0]["original"] = example_song_data
    spot_songs[0]["spotify"] = example_song_out
    spot_songs[0]["found"] = True

    spot_songs[1]["original"] = {}
    spot_songs[1]["spotify"] = None
    spot_songs[1]["found"] = False
