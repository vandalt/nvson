import os

from spotipy import Spotify
from spotipy.oauth2 import SpotifyClientCredentials


def init_spotify_client(config: dict):
    """Initialize Spotify client with credentials from environment variables"""
    id_var = "SPOTIFY_CLIENT_ID"
    secret_var = "SPOTIFY_CLIENT_SECRET"
    client_id = config.get(id_var, os.getenv(id_var))
    client_secret = config.get(secret_var, os.getenv(secret_var))

    if not client_id or not client_secret:
        raise ValueError(
            "Missing Spotify credentials. Set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET environment variables."
        )

    credentials = SpotifyClientCredentials(
        client_id=client_id, client_secret=client_secret
    )
    return Spotify(client_credentials_manager=credentials)


def search_song_on_spotify(song_data: dict, spotify_client: Spotify):
    """Search for a single song on Spotify and return the best match

    Args:
        song_data: Dictionary with keys 'title', 'artists', optionally 'album'
        spotify_client: Spotify client instance

    Returns:
        Dictionary with Spotify track info or None if not found
    """
    title = song_data.get("title", "")
    artists = song_data.get("artists", "")
    album = song_data.get("album", "")

    # Build search query
    query_parts = []
    if title:
        query_parts.append(f"track:{title}")
    if artists:
        query_parts.append(f"artist:{artists}")

    query = " ".join(query_parts)

    try:
        results = spotify_client.search(q=query, type="track", limit=5)

        if results["tracks"]["items"]:
            # Return the first result (best match)
            track = results["tracks"]["items"][0]
            return {
                "spotify_id": track["id"],
                "spotify_uri": track["uri"],
                "spotify_url": track["external_urls"]["spotify"],
                "name": track["name"],
                "artists": [artist["name"] for artist in track["artists"]],
                "album": track["album"]["name"],
                "popularity": track["popularity"],
            }

        return None

    except Exception as e:
        print(f"Error searching for '{title}' by '{artists}': {e}")
        return None


def search_songs_on_spotify(songs):
    """Search for multiple songs on Spotify

    Args:
        songs: List of song dictionaries from fetcher.py

    Returns:
        List of dictionaries with original song data and Spotify results
    """
    spotify_client = init_spotify_client()
    results = []

    for i, song in enumerate(songs, 1):
        print(
            f"Searching {i}/{len(songs)}: {song.get('title', 'Unknown')} - {song.get('artists', 'Unknown')}"
        )

        spotify_result = search_song_on_spotify(song, spotify_client)

        result = {
            "original": song,
            "spotify": spotify_result,
            "found": spotify_result is not None,
        }
        results.append(result)

    return results
