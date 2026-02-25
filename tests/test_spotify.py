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


@pytest.fixture
def spotify_oauth_manager(config):
    return SpotifyManager(config, use_oauth=True)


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


@pytest.mark.skipif(
    not os.path.exists(".cache"),
    reason="OAuth cache not found - authenticate once first",
)
def test_create_playlist(spotify_oauth_manager):
    """Test creating and deleting a playlist"""
    # Create playlist
    playlist = spotify_oauth_manager.create_playlist(
        name="Test Playlist", description="Test playlist for pytest", public=False
    )

    assert playlist is not None
    assert "id" in playlist
    assert playlist["name"] == "Test Playlist"

    # Clean up
    spotify_oauth_manager.delete_playlist(playlist["id"])


@pytest.mark.skipif(
    not os.path.exists(".cache"),
    reason="OAuth cache not found - authenticate once first",
)
def test_create_playlist_with_song(spotify_oauth_manager, example_song_out):
    """Test creating a playlist and adding a song to it"""
    # Create playlist
    playlist = spotify_oauth_manager.create_playlist(
        name="Test Playlist with Song",
        description="Test playlist with song for pytest",
        public=False,
    )

    assert playlist is not None
    assert "id" in playlist
    playlist_id = playlist["id"]

    # Add song to playlist
    result = spotify_oauth_manager.add_song_to_playlist(playlist_id, example_song_out)
    assert result is not None

    # Clean up
    spotify_oauth_manager.delete_playlist(playlist_id)


@pytest.mark.skipif(
    not os.path.exists(".cache"),
    reason="OAuth cache not found - authenticate once first",
)
def test_add_song_to_existing_playlist(spotify_oauth_manager, example_song_out):
    """Test adding a song to an existing playlist"""
    playlist_id = "2scX16y4BUP6601ltLW6q4"

    # Get playlist before adding
    playlist_before = spotify_oauth_manager.client.playlist(playlist_id)
    tracks_before = playlist_before["tracks"]["total"]

    # Add song to playlist
    result = spotify_oauth_manager.add_song_to_playlist(playlist_id, example_song_out)
    assert result is not None

    # Get playlist after adding
    playlist_after = spotify_oauth_manager.client.playlist(playlist_id)
    tracks_after = playlist_after["tracks"]["total"]

    # Verify length increased
    assert tracks_after == tracks_before + 1

    # Verify song is in playlist
    track_uris = [item["track"]["uri"] for item in playlist_after["tracks"]["items"]]
    assert example_song_out["spotify_uri"] in track_uris

    # Clean up - remove the song we just added if more than 100 to keep reasonable length
    if tracks_after > 100:
        spotify_oauth_manager.client.playlist_remove_all_occurrences_of_items(
            playlist_id=playlist_id,
            items=[example_song_out["spotify_uri"]]
        )


