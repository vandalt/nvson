from argparse import ArgumentParser
from nvson.fetcher import fetch_episodes, find_all_songs
from nvson.spotify import SpotifyManager
import requests
import yaml


def main():
    parser = ArgumentParser(
        "nvson", description="Importer liste de lecture nouveaux sons"
    )
    parser.add_argument(
        "--max-episodes",
        type=int,
        default=1,
        help="Maximum number of episodes to process (default: 1)",
    )
    args = parser.parse_args()

    # Fetch episodes
    print(f"Fetching {args.max_episodes} most recent episode(s)...\n")
    episode_links = fetch_episodes(max_episodes=args.max_episodes)
    print(f"Found {len(episode_links)} episode(s)\n")

    # Load Spotify config
    with open("config/spot.yaml") as f:
        conf = yaml.safe_load(f)
    spotify_manager = SpotifyManager(conf, use_oauth=True)

    # Process each episode
    for episode_link in episode_links:
        print(f"{'=' * 60}")
        print(f"Processing: {episode_link}")

        # Fetch episode HTML
        html = requests.get(episode_link).text
        songs = find_all_songs(html)
        print(f"Found {len(songs)} songs in episode")

        # Search for songs on Spotify
        print("Searching songs on Spotify...")
        search_results = spotify_manager.search_songs(songs)
        found_songs = [
            result["spotify"] for result in search_results if result["found"]
        ]
        print(f"Found {len(found_songs)}/{len(songs)} songs on Spotify")

        if not found_songs:
            print("No songs found on Spotify, skipping playlist creation")
            continue

        # Create playlist
        episode_name = episode_link.split("/")[-1].replace("-", " ").title()
        playlist_name = f"Nouveaux Sons - {episode_name}"
        print(f"Creating playlist: {playlist_name}")
        playlist = spotify_manager.create_playlist(
            name=playlist_name, description=f"Songs from {episode_link}", public=False
        )

        # Add songs to playlist
        print(f"Adding {len(found_songs)} songs to playlist...")
        spotify_manager.add_songs_to_playlist(playlist["id"], found_songs)

        print(f"✓ Playlist created: {playlist['external_urls']['spotify']}")
        print()
