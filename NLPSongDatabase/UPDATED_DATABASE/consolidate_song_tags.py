"""Merge tagged song JSON files and count songs under the consolidated labels."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory


DEFAULT_FILES = (
    "rap_songs_2026_tagged.json",
    "pop_songs_2026_tagged.json",
    "rock_songs_2026_tagged.json",
    "topic_coverage_250_songs_tagged.json",
)

# Each output label also maps to itself, so previously consolidated files work.
GROUPS = {
    "Sexual content": ("Sexual innuendo", "Sexual exploitation and grooming"),
    "Dangerous content": (
        "Self-harm and suicide", "Disordered eating", "Dangerous acts and challenges",
        "Weapons and explosives", "Abuse and neglect", "Gambling",
        "Scams and deceptive promotions",
    ),
    "Smoking, Vaping, or drug use": ("Tobacco and vaping", "Drug use"),
    "Horror and Disturbing themes": ("Graphic injury and gore",),
    "Harassment and Bullying": ("Slurs and hateful language", "Threats of violence"),
    "Profanity": (),
    "Violence": (),
    "Alcohol use": (),
}


def normalized(text):
    return " ".join(text.split()).casefold()


LABEL_MAP = {
    normalized(label): target
    for target, aliases in GROUPS.items()
    for label in (target, *aliases)
}


def read_records(path):
    try:
        records = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: {error}") from error
    if not isinstance(records, list):
        raise ValueError(f"{path}: expected a JSON array of songs")

    for number, song in enumerate(records, 1):
        location = f"{path}, song {number}"
        if not isinstance(song, dict):
            raise ValueError(f"{location}: expected a song object")
        for field in ("Artist", "Name", "Genre", "Lyrics"):
            if not isinstance(song.get(field), str):
                raise ValueError(f"{location}: {field} must be a string")
        if not song["Artist"].strip() or not song["Name"].strip():
            raise ValueError(f"{location}: Artist and Name must be filled in")
        tags = song.get("Tags")
        if not isinstance(tags, list) or any(
            not isinstance(tag, str) or not tag.strip() for tag in tags
        ):
            raise ValueError(f"{location}: Tags must be a list of labels or []")
        yield song


def count_tags(tag_lists):
    return Counter(tag for tags in tag_lists for tag in tags)


def consolidate(paths):
    merged = {}
    by_file = []
    input_count = 0
    for path in paths:
        file_tags = defaultdict(set)
        for song in read_records(path):
            input_count += 1
            # Compare lyrics without changing the text stored in the output.
            # Distinct lyric versions and different artists' covers stay separate.
            key = (
                normalized(song["Artist"]), normalized(song["Name"]),
                " ".join(song["Lyrics"].split()),
            )
            labels = list(dict.fromkeys(
                LABEL_MAP.get(normalized(tag), tag.strip()) for tag in song["Tags"]
            ))
            file_tags[key].update(labels)
            if key not in merged:
                merged[key] = {**song, "Tags": labels}
                continue

            previous = merged[key]
            previous["Tags"] = list(dict.fromkeys([*previous["Tags"], *labels]))
            genres = previous["Genre"].split(" / ") + song["Genre"].split(" / ")
            previous["Genre"] = " / ".join(dict.fromkeys(g for g in genres if g))
        by_file.append(count_tags(file_tags.values()))
    return list(merged.values()), by_file, input_count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path, help="Defaults to the four tagged JSON files.")
    parser.add_argument("--output-dir", type=Path, default=Path("."), help="Output folder (default: current folder).")
    args = parser.parse_args()
    paths = args.files or [Path(name) for name in DEFAULT_FILES]
    json_path = args.output_dir / "all_songs_consolidated.json"
    csv_path = args.output_dir / "consolidated_tag_counts.csv"

    try:
        sources = {path.resolve() for path in paths}
        if sources.intersection((json_path.resolve(), csv_path.resolve())):
            raise ValueError("Choose a separate --output-dir to preserve the input files.")
        songs, by_file, input_count = consolidate(paths)
        totals = count_tags(song["Tags"] for song in songs)
        labels = sorted(set(GROUPS) | set(totals), key=lambda label: (-totals[label], label))

        args.output_dir.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.output_dir) as directory:
            temp_json = Path(directory) / json_path.name
            temp_csv = Path(directory) / csv_path.name
            with temp_json.open("w", encoding="utf-8") as file:
                json.dump(songs, file, ensure_ascii=False, indent=2)
                file.write("\n")
            with temp_csv.open("w", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["Tag", *(path.name for path in paths), "Unique songs"])
                for label in labels:
                    writer.writerow([label, *(counts[label] for counts in by_file), totals[label]])
            temp_json.replace(json_path)
            temp_csv.replace(csv_path)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not consolidate songs: {error}\n")

    tagged = sum(bool(song["Tags"]) for song in songs)
    print(f"{input_count} entries merged into {len(songs)} songs ({tagged} tagged, {len(songs) - tagged} untagged).")
    for label in labels:
        print(f"{label:<32} {totals[label]:>5}")
    print(f"Total tag assignments: {sum(totals.values())}")
    print(f"Saved {json_path} and {csv_path}")


if __name__ == "__main__":
    main()
