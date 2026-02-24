from argparse import ArgumentParser
from nvson.fetcher import fetch_episodes, find_all_songs
from nvson.spotify import init_spotify_client
import yaml


def main():
    parser = ArgumentParser(
        "nvson", description="Importer liste de lecture nouveaux sons"
    )
    parser.parse_args()

    verbose = True

    # Fetch all episodes
    print("Fetching all episodes...\n")
    links = fetch_episodes(max_episodes=1)
    print(f"\n{'=' * 60}")
    print(f"Total: {len(links)} unique episodes found\n")
    if verbose:
        for link in links:
            print(link)

    # TODO: Testing single episode for now
    import requests

    html = requests.get(links[0]).text

    songs = find_all_songs(html)

    # # Extract and display songs
    # print(f"\nFound {len(songs)} songs in episode:\n")
    # for i, song in enumerate(songs, 1):
    #     print(f"Song {i}:")
    #     for key, value in song.items():
    #         print(f"  {key}: {value}")
    #     print()
    

    # TODO: Better config location/mechanism
    with open("config/spot.yaml") as f:
        conf = yaml.safe_load(f)
    __import__('ipdb').set_trace()
    spot = init_spotify_client(conf)
    spotify_song = search_song_on_spotify(songs[0], spot)
    
    print(spot)
