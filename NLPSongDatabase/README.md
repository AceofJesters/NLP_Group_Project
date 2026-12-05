# NLP Song Database

Use this project to match lyrics to song records, label their content in Label Studio, and save the selected labels in the dataset. Each JSON record has five fields: `Artist`, `Name`, `Genre`, `Lyrics`, and `Tags`. The same scripts work for rock, pop, and rap.

## Quick start with rocklyrics.txt

Keep `import_song_lyrics.py`, `rocklyrics.txt`, and `rock_songs_2026.json` together in your project folder. On macOS, run these commands in Terminal. Adjust the first line if you keep the project somewhere else.

```bash
cd "$HOME/Desktop/NLP Song Database"
source .venv/bin/activate

python import_song_lyrics.py rocklyrics.txt \
  --songs rock_songs_2026.json \
  --output rock_songs_2026_with_lyrics.json
```

On a new checkout, create the environment with `python3 -m venv .venv` from the project folder before running the activation command. Both scripts use Python’s standard library. You only need to install Label Studio if you want to use the labeling interface.

## How the lyrics importer works

Save the input as UTF-8 plain text. Put each song title in double quotes on its own line, followed by the lyrics. For example, this illustrates the format with sample text:

```text
"Loser"
First line of your transcription.
Second line of your transcription.

"Orbiter"
First line for the next song.
```

The importer matches titles while ignoring capitalization, accents, and punctuation. It joins lyric lines with spaces, strips apostrophes and double quotes from the lyrics, and skips standalone bracketed section labels such as `[Chorus]`. It updates the songs included in the text file and lists any songs still missing lyrics. Each title must identify one song in the chosen dataset.

For a later batch, use the latest populated JSON as `--songs` and give `--output` a new filename. For another genre, change all three filenames in the quick-start command. Omitting `--songs` selects the rap dataset by default and can cause an `Unknown song title` error when importing rock or pop.

## Prepare tasks for Label Studio

From the same activated environment, run:

```bash
python song_label_studio.py prepare \
  rock_songs_2026_with_lyrics.json \
  rock_label_studio_tasks.json
```

This creates one task per song with lyrics. Each task carries its artist, title, and lyric text. You choose the tags in Label Studio.

For a first-time local installation, run `python -m pip install -U label-studio`. Launch it with `label-studio` and open [localhost:8080](http://localhost:8080). If startup reports `Unknown option 'send_default_pii'`, run `python -m pip install 'sentry-sdk<3'` in the activated environment, then launch it again.

1. Open your song-labeling project or create one. For a new project, paste the XML below into **Settings → Labeling Interface → Code** and save.
2. Import `rock_label_studio_tasks.json`. Open each task, select every applicable label, and click **Submit**.
3. Export in **JSON** format and save the download in the project folder as `rock_label_studio_export.json`. The merge script reads the annotations from this full export.

<details>
<summary>Label Studio configuration for the 20 content tags</summary>

```xml
<View>
  <Text name="text" value="$text"/>
  <Choices name="video_labeling" toName="text" choice="multiple" showInline="false">
    <Choice value="Profanity"/>
    <Choice value="Slurs and hateful language"/>
    <Choice value="Harassment and bullying"/>
    <Choice value="Threats of violence"/>
    <Choice value="Violence"/>
    <Choice value="Graphic injury and gore"/>
    <Choice value="Sexual content"/>
    <Choice value="Sexual innuendo"/>
    <Choice value="Sexual exploitation and grooming"/>
    <Choice value="Drug use"/>
    <Choice value="Alcohol use"/>
    <Choice value="Tobacco and vaping"/>
    <Choice value="Self-harm and suicide"/>
    <Choice value="Disordered eating"/>
    <Choice value="Dangerous acts and challenges"/>
    <Choice value="Weapons and explosives"/>
    <Choice value="Abuse and neglect"/>
    <Choice value="Gambling"/>
    <Choice value="Scams and deceptive promotions"/>
    <Choice value="Horror and disturbing themes"/>
  </Choices>
  <Header value="Please provide additional comments"/>
  <TextArea name="comments" toName="text" required="false"/>
</View>
```

</details>

## Merge the labels into the dataset

After exporting, press **Ctrl+C** in the terminal running the local server. Use the same populated song file you used for `prepare`:

```bash
python song_label_studio.py merge \
  rock_songs_2026_with_lyrics.json \
  rock_label_studio_export.json \
  rock_songs_2026_tagged.json
```

The final file contains all song records. The script matches by artist and title, verifies that the lyric text matches, and copies the latest completed annotation’s choices into `Tags`. A submitted annotation with no choices produces `[]`. Songs without a completed annotation keep their previous tags. Optional comments are available in the raw Label Studio export.
