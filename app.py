import json
import os
import sys
import time
import traceback
import logging
import re
from pathlib import Path
from mutagen.id3 import ID3, APIC, TIT2, TPE1, TALB, TCOM, TPE3, TPUB
from mutagen.easyid3 import EasyID3
from mutagen.id3 import POPM


def app_data_dir():
    # Windows-style unique per-user app dir. Frozen (installed) app uses the
    # Linux equivalent of %APPDATA%; dev-from-source keeps project-relative
    # paths so the git tree stays clean.
    if getattr(sys, "frozen", False):
        if sys.platform == "win32":
            base = Path(os.environ.get("LOCALAPPDATA", Path.home()))
            return base / "mp3-automaton"
        xdg = os.environ.get("XDG_DATA_HOME")
        return Path(xdg).joinpath("mp3-automaton") if xdg else Path.home() / ".local" / "share" / "mp3-automaton"
    return Path(__file__).resolve().parent


def app_config_dir():
    if getattr(sys, "frozen", False):
        if sys.platform == "win32":
            base = Path(os.environ.get("APPDATA", Path.home()))
            return base / "mp3-automaton"
        xdg = os.environ.get("XDG_CONFIG_HOME")
        return Path(xdg).joinpath("mp3-automaton") if xdg else Path.home() / ".config" / "mp3-automaton"
    return app_data_dir()


BASE_DIR = app_data_dir()
CONFIG_DIR = app_config_dir()
BASE_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_DIR.mkdir(parents=True, exist_ok=True)


# Set up logging. StreamHandler only when a live stdout exists (windowed/frozen).
_handlers = [logging.FileHandler(BASE_DIR / "file_store.log", encoding="utf-8")]
if sys.stdout is not None:
    _handlers.append(logging.StreamHandler())
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', handlers=_handlers)

# Allow the UI/tests to forward log records (e.g. to a Qt pane) without stdout.
def add_log_handler(handler):
    logging.getLogger().addHandler(handler)


####################### Settings ################################################

def load_settings():
    path = CONFIG_DIR / "settings.json"
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_settings(settings):
    path = CONFIG_DIR / "settings.json"
    path.write_text(json.dumps(settings, indent=2), encoding="utf-8")


_settings = load_settings()


def get_sample_file():
    raw = _settings.get("sample_file")
    if not isinstance(raw, str) or not raw.strip():
        return None
    return Path(raw).expanduser()


def save_sample_file(path):
    global _settings
    if path is None or not str(path).strip():
        _settings.pop("sample_file", None)
    else:
        _settings["sample_file"] = str(Path(path))
    save_settings(_settings)


####################### Metadata mapping ######################################

COVER_EXTENSIONS = (".png", ".jpg", ".jpeg")
LOCAL_COVER_NAMES = ("cover.png", "cover.jpg", "cover.jpeg")
TRIM_STOP_CHARS = set("'\"()[]{}‘’“”")
RATING_BY_STARS = (0, 1, 64, 128, 196, 255)

METADATA_FIELDS = (
    ("artist", "Artist"),
    ("album", "Album"),
    ("albumartist", "Album artist"),
    ("title", "Title"),
    ("conductor", "DKM / Conductor"),
    ("composer", "Composer"),
    ("publisher", "Publisher"),
    ("rating", "Rating"),
)
METADATA_FIELD_LABELS = dict(METADATA_FIELDS)
METADATA_SOURCES = ("disabled", "folder", "filename", "fixed", "auto")


def default_metadata_config():
    return {
        "embed_cover": True,
        "local_cover": True,
        "global_cover": "",
        "fields": {
            "artist": {"source": "folder", "index": 1, "fixed": "", "default": "", "trim": True},
            "album": {"source": "folder", "index": 2, "fixed": "", "default": "", "trim": True},
            "albumartist": {"source": "folder", "index": 3, "fixed": "", "default": "", "trim": True},
            "title": {"source": "filename", "index": None, "fixed": "", "default": "", "trim": True},
            "conductor": {
                "source": "auto", "index": None, "fixed": "",
                "default": "DKM Masjid Zaadul Ma'aad Balikpapan", "trim": False,
            },
            "composer": {
                "source": "fixed", "index": None, "fixed": "Studio Ibnul Qoyyim Balikpapan",
                "default": "Studio Ibnul Qoyyim Balikpapan", "trim": False,
            },
            "publisher": {
                "source": "fixed", "index": None, "fixed": "Thalab Ilmu Syar'i",
                "default": "Thalab Ilmu Syar'i", "trim": False,
            },
            "rating": {
                "source": "fixed", "index": None, "fixed": "128",
                "default": "128", "trim": False,
            },
        },
    }


def _normalize_metadata_config(raw):
    cfg = default_metadata_config()
    if not isinstance(raw, dict):
        return cfg
    cfg["embed_cover"] = bool(raw.get("embed_cover", cfg["embed_cover"]))
    cfg["local_cover"] = bool(raw.get("local_cover", cfg["local_cover"]))
    global_cover = raw.get("global_cover", cfg["global_cover"])
    cfg["global_cover"] = "" if global_cover is None else str(global_cover).strip()
    raw_fields = raw.get("fields")
    if not isinstance(raw_fields, dict):
        return cfg
    for key, default_spec in cfg["fields"].items():
        item = raw_fields.get(key)
        if not isinstance(item, dict):
            continue
        source = item.get("source", default_spec["source"])
        if source not in METADATA_SOURCES or (source == "auto" and key != "conductor"):
            source = "disabled"
        index = item.get("index", default_spec["index"])
        try:
            index = int(index) if index not in (None, "") else None
        except (TypeError, ValueError):
            index = default_spec["index"]
        if source == "folder" and (index is None or index < 1):
            index = default_spec["index"] if default_spec["index"] else 1
        fixed = item.get("fixed", default_spec["fixed"])
        default = item.get("default", default_spec["default"])
        cfg["fields"][key] = {
            "source": source,
            "index": index,
            "fixed": "" if fixed is None else str(fixed),
            "default": "" if default is None else str(default),
            "trim": bool(item.get("trim", default_spec["trim"])),
        }
    return cfg


def _rating_value(value):
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    return number if 0 <= number <= 255 else None


def stars_to_rating(stars):
    try:
        stars = int(stars)
    except (TypeError, ValueError):
        stars = 0
    return RATING_BY_STARS[max(0, min(5, stars))]


def rating_to_stars(value):
    number = _rating_value(value)
    if number is None:
        return 0
    return min(range(len(RATING_BY_STARS)), key=lambda stars: abs(RATING_BY_STARS[stars] - number))


def rating_stars_text(value):
    stars = rating_to_stars(value)
    return "★" * stars + "☆" * (5 - stars)


def validate_metadata_config(raw):
    cfg = _normalize_metadata_config(raw)
    errors = []
    used_sources = {}
    for key, label in METADATA_FIELDS:
        spec = cfg["fields"][key]
        source = spec["source"]
        if source == "folder":
            index = spec["index"]
            if index is None or index < 1:
                errors.append(f"{label}: folder number must be 1 or more.")
            if index:
                used_sources.setdefault(("folder", index), []).append(label)
        elif source == "filename":
            used_sources.setdefault(("filename", None), []).append(label)
        if key == "rating":
            for name in ("fixed", "default"):
                value = spec[name].strip()
                if value and _rating_value(value) is None:
                    errors.append(f"{label}: {name} value must be a number from 0 to 255.")
    for (kind, index), labels in used_sources.items():
        if len(labels) > 1:
            source_name = f"Folder {index}" if kind == "folder" else "Filename"
            errors.append(f"{source_name} is assigned to multiple fields: {', '.join(labels)}.")
    if cfg["global_cover"]:
        cover_path = Path(cfg["global_cover"]).expanduser()
        if cover_path.suffix.lower() not in COVER_EXTENSIONS:
            errors.append("Cover art: global cover file must be a .png, .jpg, or .jpeg file.")
        elif not cover_path.is_file():
            errors.append("Cover art: global cover file does not exist.")
    return errors


def get_metadata_config():
    return _normalize_metadata_config(_settings.get("metadata"))


def save_metadata_config(config):
    global _settings
    cfg = _normalize_metadata_config(config)
    errors = validate_metadata_config(cfg)
    if errors:
        raise ValueError("\n".join(errors))
    _settings["metadata"] = cfg
    save_settings(_settings)


def trim_leading_nonletters(value):
    if not isinstance(value, str):
        return value
    for index, char in enumerate(value):
        if char in TRIM_STOP_CHARS or char.isalpha():
            return value[index:].strip()
    return value.strip()


def _relative_audio_path(file_path, root):
    path = Path(file_path)
    root = Path(root)
    try:
        return path.resolve().relative_to(root.resolve())
    except ValueError:
        try:
            return path.relative_to(root)
        except ValueError:
            return None


def evaluate_metadata(file_path, config=None, watch_root=None):
    cfg = _normalize_metadata_config(config) if config is not None else get_metadata_config()
    root = Path(watch_root) if watch_root is not None else watch_dir
    rel = _relative_audio_path(file_path, root)
    if rel is None:
        folders = []
        filename = Path(file_path).stem
        rel = Path(Path(file_path).name)
    else:
        parts = rel.parts
        folders = list(parts[:-1])
        filename = Path(parts[-1]).stem if parts else ""
    results = {}
    resolved = {}
    for key, label in METADATA_FIELDS:
        spec = cfg["fields"][key]
        source = spec["source"]
        entry = {
            "source": source,
            "index": spec["index"],
            "source_value": None,
            "value": None,
            "status": "disabled",
            "message": "",
        }
        if source == "disabled":
            results[key] = entry
            continue
        raw = None
        missing_reason = "source is empty"
        if source == "folder":
            index = spec["index"]
            if index is None or index < 1:
                missing_reason = "invalid folder number"
            elif index > len(folders):
                missing_reason = f"Folder {index} not found"
            else:
                raw = folders[index - 1]
        elif source == "filename":
            raw = filename
            missing_reason = "filename is empty"
        elif source == "fixed":
            raw = spec["fixed"]
            missing_reason = "fixed value is empty"
        elif source == "auto" and key == "conductor":
            album_value = resolved.get("album")
            if album_value:
                raw = extract_dkm_segment(str(album_value))
                if not raw:
                    missing_reason = "no DKM segment in album"
            else:
                missing_reason = "album value unavailable"
        else:
            missing_reason = "unsupported source"

        if isinstance(raw, str):
            if source in ("folder", "filename") and spec["trim"]:
                raw = trim_leading_nonletters(raw)
            raw = raw.strip()
        if raw:
            entry["source_value"] = raw

        value = raw if raw else None
        if value is not None and key == "rating":
            parsed = _rating_value(value)
            if parsed is None:
                missing_reason = f"invalid rating {value!r}"
                value = None
                entry["source_value"] = raw
            else:
                value = parsed

        if value is not None:
            entry["status"] = "ok"
            entry["value"] = value
        else:
            default_text = spec["default"].strip()
            default_value = None
            if default_text:
                if key == "rating":
                    default_value = _rating_value(default_text)
                    if default_value is None:
                        missing_reason = f"invalid default rating {default_text!r}"
                else:
                    default_value = default_text
            if default_value is not None:
                entry["status"] = "fallback"
                entry["value"] = default_value
                entry["message"] = f"{label}: {missing_reason}; using default {default_value!r}"
            else:
                entry["status"] = "missing"
                entry["value"] = None
                entry["message"] = f"{label}: {missing_reason}; leaving unchanged"
        results[key] = entry
        if entry["value"] is not None:
            resolved[key] = entry["value"]
    return {
        "path": rel,
        "folders": folders,
        "filename": filename,
        "embed_cover": cfg["embed_cover"],
        "local_cover": cfg["local_cover"],
        "global_cover": cfg["global_cover"],
        "results": results,
        "values": resolved,
    }


# ponytail: dev-only feature, never surfaced in UI
ENABLE_LIGHTWEIGHT = os.environ.get("MP3BOT_DEV_LIGHTWEIGHT") == "1"

####################### Define the directory to watch and the history file ##############################

watch_dir = Path(_settings.get("watch_dir", str(BASE_DIR / "inputFolder")))  # sesuaikan dengan nama folder yang akan digunakan untuk menyimpan rekaman
history_file = BASE_DIR / "history.txt"  # jangan dirubah

def set_watch_dir(path):
    global watch_dir
    watch_dir = Path(path)
    _settings["watch_dir"] = str(watch_dir)
    save_settings(_settings)


def set_interval(seconds):
    _settings["interval"] = int(seconds)
    save_settings(_settings)

# Create the history file if it doesn't exist
history_file.touch(exist_ok=True)

####################### Create the share folder if it doesn't exist #####################################
share_dir = BASE_DIR / "share"  # sesuaikan dengan nama folder yang akan digunakan untuk rekaman-rekaman share telegram
share_dir.mkdir(exist_ok=True)  # jangan dirubah

# Read existing history
with history_file.open("r", encoding="utf-8") as f:
    history = {line.strip() for line in f if line.strip()}


def export_history(destination):
    destination = Path(destination).expanduser()
    destination.parent.mkdir(parents=True, exist_ok=True)
    entries = sorted(history)
    destination.write_text(
        "\n".join(entries) + ("\n" if entries else ""),
        encoding="utf-8",
    )
    return len(entries)


def _remap_history_path(raw_path, old_root, new_root):
    if old_root is None or new_root is None:
        return raw_path
    try:
        relative = Path(raw_path).relative_to(Path(old_root).expanduser())
    except ValueError:
        return raw_path
    return str(Path(new_root).expanduser() / relative)


def plan_history_import(source, old_root=None, new_root=None, existing=None):
    old_text = str(old_root).strip() if old_root is not None else ""
    new_text = str(new_root).strip() if new_root is not None else ""
    if bool(old_text) != bool(new_text):
        raise ValueError("Provide both old and new folder roots for remapping.")
    old_path = Path(old_text).expanduser() if old_text else None
    new_path = Path(new_text).expanduser() if new_text else None
    source_path = Path(source).expanduser()
    lines = [
        line.strip()
        for line in source_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    seen = set(history if existing is None else existing)
    additions = []
    duplicates = 0
    remapped = 0
    for raw_path in lines:
        mapped = _remap_history_path(raw_path, old_path, new_path)
        if mapped in seen:
            duplicates += 1
            continue
        seen.add(mapped)
        additions.append(mapped)
        if mapped != raw_path:
            remapped += 1
    return {
        "source": str(source_path),
        "old_root": str(old_path) if old_path is not None else None,
        "new_root": str(new_path) if new_path is not None else None,
        "entries": additions,
        "total": len(lines),
        "new": len(additions),
        "duplicates": duplicates,
        "remapped": remapped,
    }


def _append_history_paths(paths):
    if not paths:
        return
    history_file.parent.mkdir(parents=True, exist_ok=True)
    prefix = ""
    if history_file.exists() and history_file.stat().st_size > 0:
        with history_file.open("rb") as f:
            f.seek(-1, os.SEEK_END)
            if f.read(1) not in (b"\n", b"\r"):
                prefix = "\n"
    with history_file.open("a", encoding="utf-8") as f:
        f.write(prefix + "".join(f"{path}\n" for path in paths))


def apply_history_import(plan):
    entries = list(plan.get("entries", []))
    additions = [path for path in entries if path not in history]
    _append_history_paths(additions)
    history.update(additions)
    return {
        "added": len(additions),
        "new": len(additions),
        "duplicates": plan.get("duplicates", 0) + len(entries) - len(additions),
        "remapped": plan.get("remapped", 0),
        "total": plan.get("total", len(entries)),
    }


def import_history(source, old_root=None, new_root=None):
    plan = plan_history_import(source, old_root, new_root)
    result = apply_history_import(plan)
    result["source"] = plan["source"]
    return result


class FileStore:
    def __init__(self):
        self.new_files = []

    def add_file(self, file_path):
        self.new_files.append(file_path)

    def has_new_files(self):
        return len(self.new_files) > 0

    def clear_files(self):
        self.new_files.clear()

file_store = FileStore()

def log_existing_files():
    # Intro message
    logging.info(f'\n--------------------------------------------\nMp3 bot program start.\n--------------------------------------------\n\n////////////////////////////////////////////////////////////////// \nHello user! you may not know us but, we hope you do your best for our community\n//////////////////////////////////////////////////////////////////\n')
    # Log all files that already exist in the folder (including subfolders) at startup
    for file_path in watch_dir.rglob("*.mp3"):
        if str(file_path) not in history:
            logging.info(f'"{file_path}" has not been saved yet')
        # else:
            # logging.info(f'"{file_path}" already been saved')

def clean_title(filename):
    # Remove numbers, underscores, and symbols from the beginning of the filename
    title = re.sub(r'^\d+_', '', filename.stem)
    return title

def clean_numbers(value):
        if isinstance(value, str):
            return re.sub(r'^\d+[_\-\s]*', '', value)
        return value

def extract_dkm_segment(album_str):
    # Find substring starting with 'DKM' (case-sensitive), capturing everything after
    match = re.search(r'(DKM.*)', album_str)
    return match.group(1).strip() if match else False

def extract_conductor_from_album(album_str):
    # Example: If album is "Kajian - Ustadz Ahmad", you might want to extract "Ustadz Ahmad"
    match = re.search(r'-\s*(.+)', album_str)
    if match:
        return match.group(1).strip()
    return None

def embed_picture(audio_id3, image_path):
    try:
        mime_type = 'image/png' if image_path.suffix.lower() == '.png' else 'image/jpeg'
        with open(image_path, 'rb') as img:
            audio_id3['APIC'] = APIC(
                encoding=3,  # 3 is for UTF-8
                mime=mime_type,  # MIME type of the image
                type=3,  # 3 is for the cover (front) image
                desc=u'Cover',
                data=img.read()
            )
            audio_id3.save(v2_version=3)
    except Exception as e:
        logging.error(f'Error embedding picture {image_path}: {e}')
        traceback.print_exc()


def find_image_in_folder(folder_path):
    folder = Path(folder_path)
    if not folder.is_dir():
        return None
    try:
        files = {entry.name.lower(): entry for entry in folder.iterdir() if entry.is_file()}
    except OSError:
        return None
    for name in LOCAL_COVER_NAMES:
        image_path = files.get(name)
        if image_path is not None:
            logging.info(f'Found image: {image_path}')
            return image_path
    return None


def _is_valid_cover_file(path):
    return path.is_file() and path.suffix.lower() in COVER_EXTENSIONS


def resolve_cover_image(folder_path, config=None):
    cfg = _normalize_metadata_config(config) if config is not None else get_metadata_config()
    if not cfg["embed_cover"]:
        return None
    if cfg["local_cover"]:
        local_image = find_image_in_folder(folder_path)
        if local_image is not None:
            return local_image
    if cfg["global_cover"]:
        global_path = Path(cfg["global_cover"]).expanduser()
        if _is_valid_cover_file(global_path):
            logging.info(f'Using global cover: {global_path}')
            return global_path
        logging.warning(f'Global cover file not found or unsupported: {global_path}')
    return None


def _is_cancelled(cancel_event):
    return cancel_event is not None and cancel_event.is_set()


def process_files(cancel_event=None):
    global file_store
    for new_file_path in watch_dir.rglob("*.mp3"):
        if _is_cancelled(cancel_event):
            break
        path_text = str(new_file_path)
        if path_text not in history and new_file_path not in file_store.new_files:
            file_store.add_file(new_file_path)

def create_lightweight_version(audio_path):
    try:
        # ponytail: pydub+ffmpeg only needed here; import lazily to keep startup clean
        from pydub import AudioSegment
        try:
            import imageio_ffmpeg
            AudioSegment.converter = imageio_ffmpeg.get_ffmpeg_exe()
            AudioSegment.ffprobe = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            pass
        audio = AudioSegment.from_file(audio_path)
        bitrate = "46k"  # Set bitrate to around 46 kbps
        output_path = share_dir / audio_path.name
        audio.export(output_path, format="mp3", bitrate=bitrate)

        # Copy metadata from original file to lightweight version
        original_tags = ID3(audio_path)
        lightweight_tags = ID3(output_path)

        for tag in original_tags.keys():
            lightweight_tags[tag] = original_tags[tag]

        lightweight_tags.save(v2_version=3)

        logging.info(f'Created lightweight version with metadata: {output_path}')
    except Exception as e:
        logging.error(f'Error creating lightweight version for {audio_path}: {e}')
        traceback.print_exc()

def main(cancel_event=None):
    global file_store
    metadata_cfg = get_metadata_config()
    for new_file_path in list(file_store.new_files):
        if _is_cancelled(cancel_event):
            break
        try:
            evaluation = evaluate_metadata(new_file_path, metadata_cfg, watch_dir)
            for entry in evaluation["results"].values():
                if entry["status"] in ("fallback", "missing"):
                    logging.warning(f'"{new_file_path.name}": {entry["message"]}')
            values = evaluation["values"]

            try:
                audio = EasyID3(new_file_path)
            except Exception as e:
                logging.warning(f'Failed to load EasyID3 tags for {new_file_path}, creating new tags: {e}, but it just a gimmick and dont worry. Have a nice day sir!')
                audio = ID3()
                audio.save(new_file_path)
                audio = EasyID3(new_file_path)

            for key, tag in (
                ("artist", "artist"),
                ("album", "album"),
                ("albumartist", "albumartist"),
                ("title", "title"),
                ("conductor", "conductor"),
                ("composer", "composer"),
            ):
                if key in values:
                    audio[tag] = str(values[key])
            audio.save(v2_version=3)

            id3_tags = ID3(new_file_path)
            id3_changed = False
            if "publisher" in values:
                id3_tags.delall("TPUB")
                id3_tags.add(TPUB(encoding=3, text=str(values["publisher"])))
                id3_changed = True
            if "rating" in values:
                id3_tags.delall("POPM")
                id3_tags.add(POPM(email='mp3Bot@localhost', rating=int(values["rating"]), count=0))
                id3_changed = True
            if id3_changed:
                id3_tags.save(v2_version=3)

            logging.info(f'"{new_file_path.name}" successfully edited')

            if evaluation["embed_cover"]:
                image_path = resolve_cover_image(new_file_path.parent, metadata_cfg)
                if image_path:
                    audio_id3 = ID3(new_file_path)
                    embed_picture(audio_id3, image_path)
                    audio_id3.save(v2_version=3)
                else:
                    logging.info(f'No cover image found for {new_file_path}; leaving cover unchanged')

            # ponytail: lightweight version is dev-only, opt in via env var
            if ENABLE_LIGHTWEIGHT:
                create_lightweight_version(new_file_path)

            with history_file.open("a", encoding="utf-8") as f:
                f.write(f"{new_file_path}\n")
            history.add(str(new_file_path))

        except Exception as e:
            logging.error(f'Error processing file {new_file_path}: {e}')
            traceback.print_exc()

    file_store.clear_files()


def process_once(cancel_event=None):
    if _is_cancelled(cancel_event):
        file_store.clear_files()
        return
    process_files(cancel_event)
    if file_store.has_new_files() and not _is_cancelled(cancel_event):
        main(cancel_event)
    else:
        file_store.clear_files()

def run_forever(interval=None):
    if interval is None:
        interval = int(_settings.get("interval", 10))
    log_existing_files()
    while True:
        process_once()
        time.sleep(interval)

if __name__ == "__main__":
    log_existing_files()
    run_forever()
