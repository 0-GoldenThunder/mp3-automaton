import pathlib
import subprocess
import tempfile

import imageio_ffmpeg
from mutagen.id3 import ID3

import app


def _make_mp3(root):
    out = root / "Artist" / "Album" / "Album Artist"
    out.mkdir(parents=True, exist_ok=True)
    f = out / "01_Test Title.mp3"
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [ff, "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
         "-t", "1", "-c:a", "libmp3lame", "-y", str(f)],
        check=True, capture_output=True,
    )
    return f


def demo():
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        make_mp3 = _make_mp3(root)
        app.watch_dir = root
        app.history_file = root / "hist.txt"
        app.history = set()

        app.process_once()
        app.history_file.touch(exist_ok=True)  # process_once writes via open(a)
        history = app.history_file.read_text(encoding="utf-8")
        assert str(make_mp3) in history, "no history entry"

        tags = ID3(make_mp3)
        assert str(tags.get("TIT2")) == "Test Title", tags.get("TIT2")
        assert str(tags.get("TPE1")).endswith("Artist"), tags.get("TPE1")
        return make_mp3


if __name__ == "__main__":
    f = demo()
    print(f"SELF-CHECK PASS ({f.name})")
