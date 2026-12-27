import pathlib
import subprocess
import tempfile

import imageio_ffmpeg
from mutagen.id3 import ID3, TPE1

import app


def _make_mp3(root, folder=("Artist", "Album", "Album Artist"), name="01_Test Title.mp3"):
    out = root.joinpath(*folder)
    out.mkdir(parents=True, exist_ok=True)
    f = out / name
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [ff, "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
         "-t", "1", "-c:a", "libmp3lame", "-y", str(f)],
        check=True, capture_output=True,
    )
    return f


def mapping_demo(root):
    sample = root / "Artist" / "Album" / "Album Artist" / "01_Test Title.mp3"
    cfg = app.default_metadata_config()
    result = app.evaluate_metadata(sample, cfg, root)
    values = result["values"]
    assert values["artist"] == "Artist"
    assert values["album"] == "Album"
    assert values["albumartist"] == "Album Artist"
    assert values["title"] == "Test Title"
    assert values["conductor"] == "DKM Masjid Zaadul Ma'aad Balikpapan"
    assert result["results"]["conductor"]["status"] == "fallback"
    assert values["composer"] == "Studio Ibnul Qoyyim Balikpapan"
    assert values["publisher"] == "Thalab Ilmu Syar'i"
    assert values["rating"] == 128

    assert app.trim_leading_nonletters("01_Test") == "Test"
    assert app.trim_leading_nonletters("123 - Élève") == "Élève"
    assert app.trim_leading_nonletters("123") == "123"

    dkm = root / "DKM Masjid X" / "track.mp3"
    cfg = app.default_metadata_config()
    cfg["fields"]["album"]["index"] = 1
    cfg["fields"]["conductor"]["default"] = "Fallback DKM"
    result = app.evaluate_metadata(dkm, cfg, root)
    assert result["results"]["conductor"]["status"] == "ok"
    assert result["values"]["conductor"] == "DKM Masjid X"

    cfg = app.default_metadata_config()
    cfg["fields"]["artist"].update(source="disabled", default="Ignored")
    cfg["fields"]["album"].update(index=5, default="Fallback Album")
    result = app.evaluate_metadata(sample, cfg, root)
    assert result["results"]["artist"]["status"] == "disabled"
    assert "artist" not in result["values"]
    assert result["results"]["album"]["status"] == "fallback"
    assert result["values"]["album"] == "Fallback Album"

    cfg = app.default_metadata_config()
    cfg["skip_folders"] = 1
    assert any("Folder 1 is skipped" in e for e in app.validate_metadata_config(cfg))
    cfg["fields"]["artist"].update(source="disabled")
    cfg["fields"]["title"].update(source="folder", index=2)
    assert any("Folder 2" in e and "multiple" in e for e in app.validate_metadata_config(cfg))
    cfg["fields"]["album"].update(source="disabled")
    cfg["fields"]["albumartist"].update(source="filename")
    cfg["fields"]["title"].update(source="filename")
    assert any("Filename" in e and "multiple" in e for e in app.validate_metadata_config(cfg))


def demo():
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        original_metadata = app._settings.get("metadata")
        app._settings["metadata"] = app.default_metadata_config()
        make_mp3 = _make_mp3(root)
        app.watch_dir = root
        app.history_file = root / "hist.txt"
        app.history = set()
        try:
            mapping_demo(root)

            app.process_once()
            app.history_file.touch(exist_ok=True)  # process_once writes via open(a)
            history = app.history_file.read_text(encoding="utf-8")
            assert str(make_mp3) in history, "no history entry"

            tags = ID3(make_mp3)
            assert str(tags.get("TIT2")) == "Test Title", tags.get("TIT2")
            assert str(tags.get("TPE1")) == "Artist", tags.get("TPE1")
            assert str(tags.get("TALB")) == "Album", tags.get("TALB")
            assert str(tags.get("TPE2")) == "Album Artist", tags.get("TPE2")
            assert str(tags.get("TPE3")) == "DKM Masjid Zaadul Ma'aad Balikpapan"
            assert str(tags.get("TCOM")) == "Studio Ibnul Qoyyim Balikpapan"
            assert str(tags.get("TPUB")) == "Thalab Ilmu Syar'i"
            assert tags.getall("POPM")[0].rating == 128

            keep = _make_mp3(root, ("Other", "Other Album", "Other AA"), "02_Keep.mp3")
            keep_tags = ID3()
            keep_tags.add(TPE1(encoding=3, text=["Keep Existing"]))
            keep_tags.save(keep)
            cfg = app.default_metadata_config()
            cfg["fields"]["artist"].update(source="disabled", default="Ignored")
            app._settings["metadata"] = cfg
            app.process_once()
            assert str(ID3(keep).get("TPE1")) == "Keep Existing"
        finally:
            if original_metadata is None:
                app._settings.pop("metadata", None)
            else:
                app._settings["metadata"] = original_metadata
        return make_mp3


if __name__ == "__main__":
    f = demo()
    print(f"SELF-CHECK PASS ({f.name})")
