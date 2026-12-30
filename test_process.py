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
    assert "skip_folders" not in cfg
    assert cfg["global_cover"] == ""
    assert cfg["local_cover"] is True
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
    assert "skip_folders" not in result

    legacy = {
        "skip_folders": 4,
        "embed_cover": False,
        "fields": {
            "artist": {"source": "folder", "index": 1, "fixed": "", "default": "", "trim": True},
            "title": {"source": "filename", "index": None, "fixed": "", "default": "", "trim": False},
        },
    }
    normalized = app._normalize_metadata_config(legacy)
    assert "skip_folders" not in normalized
    assert normalized["embed_cover"] is False
    assert normalized["fields"]["artist"]["source"] == "folder"
    assert normalized["fields"]["title"]["source"] == "filename"
    assert normalized["fields"]["rating"]["fixed"] == "128"

    assert app.trim_leading_nonletters("01_Test") == "Test"
    assert app.trim_leading_nonletters("123 - Élève") == "Élève"
    assert app.trim_leading_nonletters("123") == "123"
    assert app.trim_leading_nonletters("01 - Track 2 (Live)") == "Track 2 (Live)"
    assert app.trim_leading_nonletters('01 - "Track 2"') == '"Track 2"'
    assert app.trim_leading_nonletters("01 - [Live] Track") == "[Live] Track"
    assert app.trim_leading_nonletters("[Live] 01 Track") == "[Live] 01 Track"
    assert app.trim_leading_nonletters("01 - (Intro)") == "(Intro)"
    assert app.trim_leading_nonletters("01 - {X}") == "{X}"
    assert app.trim_leading_nonletters("01 - ‘Quoted’") == "‘Quoted’"

    assert [app.stars_to_rating(s) for s in range(6)] == [0, 1, 64, 128, 196, 255]
    assert app.rating_to_stars(0) == 0
    assert app.rating_to_stars(1) == 1
    assert app.rating_to_stars(64) == 2
    assert app.rating_to_stars(128) == 3
    assert app.rating_to_stars(196) == 4
    assert app.rating_to_stars(255) == 5
    assert app.rating_stars_text(128) == "★★★☆☆"
    assert app._rating_value("128") == 128
    rating_cfg = app.default_metadata_config()
    rating_cfg["fields"]["rating"].update(source="folder", index=2, default="0")
    rating_sample = root / "Artist" / "128" / "Album Artist" / "track.mp3"
    assert app.evaluate_metadata(rating_sample, rating_cfg, root)["values"]["rating"] == 128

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
    cfg["fields"]["artist"].update(source="disabled")
    cfg["fields"]["title"].update(source="folder", index=2)
    assert any("Folder 2" in e and "multiple" in e for e in app.validate_metadata_config(cfg))
    cfg["fields"]["album"].update(source="disabled")
    cfg["fields"]["albumartist"].update(source="filename")
    cfg["fields"]["title"].update(source="filename")
    assert any("Filename" in e and "multiple" in e for e in app.validate_metadata_config(cfg))


def cover_demo(root):
    folder = root / "cover_case"
    folder.mkdir()
    global_cover = root / "global.jpg"
    global_cover.write_bytes(b"global-jpg")
    local_png = folder / "cover.png"
    local_png.write_bytes(b"local-png")
    cfg = app.default_metadata_config()
    cfg["global_cover"] = str(global_cover)
    assert app.resolve_cover_image(folder, cfg) == local_png
    local_png.unlink()
    local_jpg = folder / "cover.JPG"
    local_jpg.write_bytes(b"local-jpg")
    assert app.resolve_cover_image(folder, cfg) == local_jpg
    local_jpg.unlink()
    assert app.resolve_cover_image(folder, cfg) == global_cover
    cfg["local_cover"] = False
    local_png.write_bytes(b"local-png")
    assert app.resolve_cover_image(folder, cfg) == global_cover
    cfg = app.default_metadata_config()
    assert app.resolve_cover_image(folder, cfg) == local_png
    cfg["local_cover"] = False
    assert app.resolve_cover_image(folder, cfg) is None
    cfg["embed_cover"] = False
    cfg["local_cover"] = True
    assert app.resolve_cover_image(folder, cfg) is None
    cfg = app.default_metadata_config()
    cfg["global_cover"] = str(root / "missing.png")
    local_png.unlink()
    assert app.resolve_cover_image(folder, cfg) is None


def sample_demo(root):
    original_config_dir = app.CONFIG_DIR
    app.CONFIG_DIR = root / "config"
    app.CONFIG_DIR.mkdir()
    sample = root / "sample.mp3"
    try:
        sample.write_bytes(b"")
        app.save_sample_file(sample)
        assert app.get_sample_file() == sample
        saved = app.load_settings()
        assert saved["sample_file"] == str(sample)
        app.save_sample_file(None)
        assert app.get_sample_file() is None
        assert "sample_file" not in app._settings
    finally:
        sample.unlink(missing_ok=True)
        app.CONFIG_DIR = original_config_dir
        app._settings.pop("sample_file", None)


def history_demo(root):
    hist_file = root / "history_demo.txt"
    hist_file.write_text("existing.mp3\n", encoding="utf-8")
    app.history_file = hist_file
    app.history = {"existing.mp3"}
    import_file = root / "import_history.txt"
    import_file.write_text(
        "existing.mp3\nnew.mp3\nnew.mp3\n/old/root/sub/track.mp3\n",
        encoding="utf-8",
    )
    plan = app.plan_history_import(import_file, old_root="/old/root", new_root="/new/root")
    assert plan["new"] == 2
    assert plan["duplicates"] == 2
    assert plan["remapped"] == 1
    assert set(plan["entries"]) == {"new.mp3", "/new/root/sub/track.mp3"}
    result = app.apply_history_import(plan)
    assert result["added"] == 2
    assert app.history == {"existing.mp3", "new.mp3", "/new/root/sub/track.mp3"}
    assert hist_file.read_text(encoding="utf-8").splitlines() == [
        "existing.mp3", "new.mp3", "/new/root/sub/track.mp3",
    ]
    exported = root / "exported_history.txt"
    assert app.export_history(exported) == 3
    assert set(exported.read_text(encoding="utf-8").splitlines()) == app.history

    hist_file.write_text("existing.mp3", encoding="utf-8")
    app.history = {"existing.mp3"}
    next_import = root / "next_history.txt"
    next_import.write_text("existing.mp3\nnext.mp3\n", encoding="utf-8")
    result = app.import_history(next_import)
    assert result["added"] == 1
    assert hist_file.read_text(encoding="utf-8").splitlines() == ["existing.mp3", "next.mp3"]


def cancel_demo(root):
    app.history_file = root / "cancel_history.txt"
    app.history_file.write_text("", encoding="utf-8")
    app.history = set()
    app.file_store.clear_files()
    first = _make_mp3(root, ("Cancel", "Album", "AA"), "01_First.mp3")
    second = _make_mp3(root, ("Cancel", "Album", "AA"), "02_Second.mp3")

    class FlipEvent:
        def __init__(self):
            self.calls = 0

        def is_set(self):
            self.calls += 1
            return self.calls > 1

    app.file_store.new_files = [first, second]
    app.main(FlipEvent())
    assert str(first) in app.history
    assert str(second) not in app.history
    assert not app.file_store.has_new_files()
    assert str(ID3(first).get("TIT2")) == "First"
    assert ID3(second).get("TIT2") is None

    class SetEvent:
        def is_set(self):
            return True

    app.history = set()
    app.history_file.write_text("", encoding="utf-8")
    third = _make_mp3(root, ("Cancel", "Album", "AA"), "03_Third.mp3")
    app.process_once(SetEvent())
    assert str(third) not in app.history
    assert app.history_file.read_text(encoding="utf-8") == ""
    assert not app.file_store.has_new_files()
    assert ID3(third).get("TIT2") is None


def demo():
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        original_metadata = app._settings.get("metadata")
        original_watch_dir = app.watch_dir
        original_history_file = app.history_file
        original_history = app.history
        app._settings["metadata"] = app.default_metadata_config()
        app.watch_dir = root
        app.history_file = root / "hist.txt"
        app.history = set()
        try:
            mapping_demo(root)
            cover_demo(root)
            sample_demo(root)
            history_demo(root)

            make_mp3 = _make_mp3(root)
            app.history = set()
            app.history_file.write_text("", encoding="utf-8")
            app.process_once()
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

            cover_file = _make_mp3(root, ("Cover", "Album", "AA"), "01_Cover.mp3")
            (cover_file.parent / "cover.png").write_bytes(b"fake-png")
            app.process_once()
            apic = ID3(cover_file).getall("APIC")
            assert apic and apic[0].mime == "image/png"

            keep = _make_mp3(root, ("Other", "Other Album", "Other AA"), "02_Keep.mp3")
            keep_tags = ID3()
            keep_tags.add(TPE1(encoding=3, text=["Keep Existing"]))
            keep_tags.save(keep)
            cfg = app.default_metadata_config()
            cfg["fields"]["artist"].update(source="disabled", default="Ignored")
            cfg["embed_cover"] = False
            app._settings["metadata"] = cfg
            app.process_once()
            assert str(ID3(keep).get("TPE1")) == "Keep Existing"

            cancel_demo(root)
        finally:
            app.watch_dir = original_watch_dir
            app.history_file = original_history_file
            app.history = original_history
            if original_metadata is None:
                app._settings.pop("metadata", None)
            else:
                app._settings["metadata"] = original_metadata
        return make_mp3


if __name__ == "__main__":
    f = demo()
    print(f"SELF-CHECK PASS ({f.name})")
