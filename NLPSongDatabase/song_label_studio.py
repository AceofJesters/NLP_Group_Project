"""Convert song records to Label Studio tasks and merge raw JSON annotations."""

import argparse
import json
from pathlib import Path


def read_json(path):
    with path.open(encoding="utf-8-sig") as file:
        return json.load(file)


def song_key(record):
    return record["Artist"], record["Name"]


def make_tasks(songs):
    return [
        {"data": {"Artist": song["Artist"], "Name": song["Name"], "text": song["Lyrics"]}}
        for song in songs
        if song["Lyrics"].strip()
    ]


def merge_tags(songs, tasks):
    songs_by_key = {song_key(song): song for song in songs}
    latest_by_song = {}

    for task in tasks:
        completed = [
            annotation
            for annotation in task["annotations"]
            if not annotation.get("was_cancelled")
        ]
        if not completed:
            continue

        data = task["data"]
        key = song_key(data)
        if key not in songs_by_key:
            raise ValueError(f"Export contains an unknown song: {key!r}")
        if songs_by_key[key]["Lyrics"] != data["text"]:
            raise ValueError(f"Lyrics have changed since labeling for {key!r}")

        for annotation in completed:
            timestamp = annotation.get("updated_at") or annotation.get("created_at") or ""
            if key not in latest_by_song or timestamp >= latest_by_song[key][0]:
                latest_by_song[key] = timestamp, annotation["result"]

    for key, (_, results) in latest_by_song.items():
        choices = (
            choice
            for result in results
            if result["from_name"] == "video_labeling"
            and result["to_name"] == "text"
            and result["type"] == "choices"
            for choice in result["value"]["choices"]
        )
        songs_by_key[key]["Tags"] = list(dict.fromkeys(choices))

    return songs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    prepare = commands.add_parser("prepare", help="Create tasks for songs with lyrics.")
    prepare.add_argument("songs", type=Path)
    prepare.add_argument("output", type=Path)

    merge = commands.add_parser("merge", help="Copy selected tags from a raw JSON export.")
    merge.add_argument("songs", type=Path)
    merge.add_argument("annotations", type=Path)
    merge.add_argument("output", type=Path)

    args = parser.parse_args()
    try:
        songs = read_json(args.songs)
        if len({song_key(song) for song in songs}) != len(songs):
            raise ValueError("Each Artist and Name pair must be unique.")
        if args.command == "prepare":
            if args.output.resolve() == args.songs.resolve():
                raise ValueError("Use a separate output file for Label Studio tasks.")
            result = make_tasks(songs)
            if not result:
                raise ValueError("Add lyrics to at least one song before preparing tasks.")
        else:
            result = merge_tags(songs, read_json(args.annotations))
        with args.output.open("w", encoding="utf-8") as file:
            json.dump(result, file, ensure_ascii=False, indent=2)
            file.write("\n")
    except (KeyError, ValueError, OSError, TypeError) as error:
        parser.exit(1, f"Could not process song data: {error}\n")


if __name__ == "__main__":
    main()
