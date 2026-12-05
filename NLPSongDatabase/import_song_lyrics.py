"""Import a text file of titled lyric blocks into the rap song dataset."""

import argparse
import json
import re
import unicodedata
from pathlib import Path

TITLE = re.compile(r'^(?:\*\*)?["“](.+?)["”](?:\*\*)?$')
FEAT = re.compile(r'^(?:\*\*)?\(feat\..+\)(?:\*\*)?$', re.IGNORECASE)
SECTION = re.compile(r'^\*?\[[^\]]+\]\*?$')
QUOTE_REMOVAL = str.maketrans("", "", "'’‘\"“”")


def title_key(title):
    plain = unicodedata.normalize("NFKD", title.casefold()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", plain)


def lyric_blocks(source):
    blocks = {}
    current_title = None
    for raw_line in source.splitlines():
        line = raw_line.strip().removesuffix("\\").strip()
        if not line or line.startswith("#") or FEAT.fullmatch(line) or SECTION.fullmatch(line):
            continue

        heading = TITLE.fullmatch(line)
        if heading:
            current_title = heading[1]
            if current_title in blocks:
                raise ValueError(f"Duplicate heading: {current_title}")
            blocks[current_title] = []
        elif current_title:
            blocks[current_title].append(line.replace(r"\*", "*"))

    return {title: " ".join(lines).translate(QUOTE_REMOVAL) for title, lines in blocks.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lyrics", type=Path, help="UTF-8 text with each song under a quoted title.")
    parser.add_argument("--songs", type=Path, default=Path("rap_songs_2026.json"))
    parser.add_argument("--output", type=Path, default=Path("rap_songs_2026_with_lyrics.json"))
    args = parser.parse_args()

    try:
        songs = json.loads(args.songs.read_text(encoding="utf-8-sig"))
        by_title = {title_key(song["Name"]): song for song in songs}
        if len(by_title) != len(songs):
            raise ValueError("The dataset contains ambiguous song titles.")
        aliases = {"eversinceuleftme": "eversinceuleftmeiwentdeaf"}
        blocks = lyric_blocks(args.lyrics.read_text(encoding="utf-8-sig"))

        matched = set()
        for title, lyrics in blocks.items():
            key = title_key(title)
            key = aliases.get(key, key)
            if key not in by_title:
                raise ValueError(f"Unknown song title: {title}")
            if key in matched or not lyrics.strip():
                raise ValueError(f"Duplicate or empty lyrics for: {title}")
            by_title[key]["Lyrics"] = lyrics
            matched.add(key)
        if not matched:
            raise ValueError("No lyrics found. Put each song under its own quoted title.")

        if args.output.resolve() in {args.songs.resolve(), args.lyrics.resolve()}:
            raise ValueError("Use a separate output path so your inputs are preserved.")
        args.output.write_text(json.dumps(songs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")

    print(f"Updated {len(matched)} of {len(songs)} songs in {args.output}.")
    blanks = [song["Name"] for song in songs if not song["Lyrics"].strip()]
    if blanks:
        print("Still missing lyrics:", ", ".join(blanks))


if __name__ == "__main__":
    main()
