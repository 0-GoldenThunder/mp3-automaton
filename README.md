# Mp3 Automaton

Watches an input folder, edits MP3 metadata from the folder structure
(artist/album/album-artist/title/conductor/composer, cover art), and records
processed files in a history file.

## Desktop UI (Linux)

A PySide6 (Qt) graphical interface wraps the bot: watcher status, watch folder,
live activity log, and Start/Stop controls.

## Run from source

Requires Python 3.14 (tested on Linux).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

## Download and run the Linux release

The first release targets Linux x86-64:

```bash
curl -LO https://github.com/0-GoldenThunder/mp3-automaton/releases/download/v1.0.0/mp3-automaton-v1.0.0-linux-x86_64
curl -LO https://github.com/0-GoldenThunder/mp3-automaton/releases/download/v1.0.0/mp3-automaton-v1.0.0-linux-x86_64.sha256
sha256sum -c mp3-automaton-v1.0.0-linux-x86_64.sha256
chmod +x mp3-automaton-v1.0.0-linux-x86_64
./mp3-automaton-v1.0.0-linux-x86_64
```

The frozen app was smoke-tested on WSL2/WSLg with Wayland. Other Linux
distributions are not yet tested; a Windows release is not included yet.

## Build a single executable (Linux)

```bash
.venv/bin/pip install -r requirements-build.txt
rm -rf build dist
.venv/bin/pyinstaller --clean --noconfirm --onefile --windowed \
  --name mp3-automaton --collect-all imageio_ffmpeg \
  --hidden-import pydub main.py
# output: dist/mp3-automaton
```

## Where data lives

- **From source (dev):** the project directory (`inputFolder/`, `history.txt`,
  `file_store.log`, `share/`, `settings.json`).
- **Installed app (frozen):** a unique per-user folder like on Windows —
  data in `~/.local/share/mp3-automaton/`, settings in
  `~/.config/mp3-automaton/settings.json` (Linux `%APPDATA%` equivalents).

The watch folder and scan interval are persisted to `settings.json`.

## Dev-only feature

The lightweight-version conversion (lower bitrate MP3 into `share/`) is
enabled only for development via an env var, not exposed in the UI:

```bash
MP3BOT_DEV_LIGHTWEIGHT=1 .venv/bin/python main.py
```

## Test

```bash
.venv/bin/python test_process.py   # self-check of the processing pipeline
```

## License

ISC — see [LICENSE](LICENSE).
