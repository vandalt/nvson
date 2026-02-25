import os

from spotipy import Spotify
from spotipy.oauth2 import SpotifyOAuth


class SpotifyManager:
    """Manager for Spotify API operations with reusable client"""

    def __init__(self, config: dict, use_oauth: bool = False):
        """Initialize Spotify client with credentials from config or environment

        Args:
            config: Dictionary containing SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET,
                    and optionally SPOTIFY_REDIRECT_URI
            use_oauth: If True, use OAuth for user authentication (required for playlist operations)
                       If False, use client credentials (sufficient for search only)
        """
        id_var = "SPOTIFY_CLIENT_ID"
        secret_var = "SPOTIFY_CLIENT_SECRET"
        redirect_var = "SPOTIFY_REDIRECT_URI"
        
        client_id = config.get(id_var, os.getenv(id_var))
        client_secret = config.get(secret_var, os.getenv(secret_var))
        redirect_uri = config.get(redirect_var, os.getenv(redirect_var, "http://localhost:8888/callback"))

        if not client_id or not client_secret:
            raise ValueError(
                "Missing Spotify credentials. Set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET environment variables."
            )

        if use_oauth:
            scope = "playlist-modify-public playlist-modify-private"
            auth_manager = SpotifyOAuth(
                client_id=client_id,
                client_secret=client_secret,
                redirect_uri=redirect_uri,
                scope=scope
            )
            self.client = Spotify(auth_manager=auth_manager)
        else:
            from spotipy.oauth2 import SpotifyClientCredentials
            credentials = SpotifyClientCredentials(
                client_id=client_id, client_secret=client_secret
            )
            self.client = Spotify(client_credentials_manager=credentials)

    def search_song(self, song_data: dict):
        """Search for a single song on Spotify and return the best match

        Args:
            song_data: Dictionary with keys 'title', 'artists', optionally 'album'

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
            results = self.client.search(q=query, type="track", limit=5)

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

    def search_songs(self, songs):
        """Search for multiple songs on Spotify

        Args:
            songs: List of song dictionaries from fetcher.py

        Returns:
            List of dictionaries with original song data and Spotify results
        """
        results = []

        for i, song in enumerate(songs, 1):
            print(
                f"Searching {i}/{len(songs)}: {song.get('title', 'Unknown')} - {song.get('artists', 'Unknown')}"
            )

            spotify_result = self.search_song(song)

            result = {
                "original": song,
                "spotify": spotify_result,
                "found": spotify_result is not None,
            }
            results.append(result)

        return results

    def create_playlist(self, name: str, description: str = "", public: bool = True):
        """Create a new playlist for the authenticated user

        Args:
            name: Name of the playlist
            description: Description of the playlist
            public: Whether the playlist should be public

        Returns:
            Dictionary with playlist information including 'id' and 'external_urls'
        """
        user_id = self.client.current_user()["id"]
        playlist = self.client.user_playlist_create(
            user=user_id,
            name=name,
            public=public,
            description=description
        )
        return playlist

    def add_song_to_playlist(self, playlist_id: str, song_data: dict):
        """Add a song to a playlist using the spotify data from search_song

        Args:
            playlist_id: The Spotify playlist ID
            song_data: Dictionary returned from search_song containing 'spotify_uri'

        Returns:
            Snapshot ID of the playlist after adding the track
        """
        if not song_data or "spotify_uri" not in song_data:
            raise ValueError("Invalid song data: must contain 'spotify_uri'")
        
        result = self.client.playlist_add_items(
            playlist_id=playlist_id,
            items=[song_data["spotify_uri"]]
        )
        return result

    def add_songs_to_playlist(self, playlist_id: str, songs_data: list[dict]):
        """Add multiple songs to a playlist

        Args:
            playlist_id: The Spotify playlist ID
            songs_data: List of dictionaries returned from search_song containing 'spotify_uri'

        Returns:
            Snapshot ID of the playlist after adding the tracks
        """
        uris = [song["spotify_uri"] for song in songs_data if song and "spotify_uri" in song]
        
        if not uris:
            raise ValueError("No valid song URIs found in songs_data")
        
        # Spotify API limits batch operations to 100 items
        batch_size = 100
        results = []
        for i in range(0, len(uris), batch_size):
            batch = uris[i:i + batch_size]
            result = self.client.playlist_add_items(
                playlist_id=playlist_id,
                items=batch
            )
            results.append(result)
        
        return results

    def delete_playlist(self, playlist_id: str):
        """Delete (unfollow) a playlist

        Note: In Spotify's API, you can only unfollow a playlist, not truly delete it.
        For playlists you own, unfollowing effectively removes them from your account.

        Args:
            playlist_id: The Spotify playlist ID

        Returns:
            None
        """
        self.client.current_user_unfollow_playlist(playlist_id)
        return None
