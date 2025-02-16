import traceback
import re
from pathlib import Path
from mutagen.id3 import ID3, TIT2, TPE1, TALB, TCON, TCOM, TPE3, TPUB  # Import relevant ID3 classes
from mutagen.easyid3 import EasyID3  # For handling common tags in mp3 files, you might need to install mutagen

# Define the directory to watch and the history file
watch_dir = Path("./inputFolder")
history_file = Path("history.txt")

# Define function
def clean_title(filename):
    # Remove numbers, underscores, and symbols from the beginning of the filename
    title = re.sub(r'^[^A-Za-z]+', '', filename.stem)
    return title

# Create the history file if it doesn't exist
history_file.touch(exist_ok=True)

# Read existing history
with history_file.open("r", encoding="utf-8") as f:
    history = set(line.strip() for line in f)

# Update the listener to watch all subdirectories
for new_file_path in watch_dir.rglob("*.mp3"):
    try:
        # Extract metadata info from the file path
        parts = new_file_path.parts
        if len(parts) < 4:
            print(f"Invalid path: {new_file_path}")
            continue
        
        artist, album, album_artist = parts[-4], parts[-3], parts[-2]

        # Add title
        title = clean_title(new_file_path)

        try:
            # Try loading existing tags with EasyID3
            audio = EasyID3(new_file_path)
        except:
            # Create new ID3 tags if they don't exist
            audio = ID3()
            audio.save(new_file_path)
            audio = EasyID3(new_file_path)

        # Update metadata
        audio['title'] = title
        audio['artist'] = artist
        audio['album'] = album
        audio['albumartist'] = album_artist
        audio['conductor'] = artist
        audio['composer'] = artist
        audio.save()

        # Update additional metadata with ID3 directly
        audio_id3 = ID3(new_file_path)
        audio_id3.add(TPUB(encoding=3, text='Radio Ibnul Qoyyim'))
        audio_id3.save()

        print(f"Metadata updated for file: {new_file_path}")

        # Add to history if successful
        history.add(str(new_file_path))
        
        # Update the history file
        with history_file.open("a", encoding="utf-8") as f:
            f.write(f"{new_file_path}\n")
    
    except Exception as e:
        # Handle exceptions without stopping the process
        traceback.print_exc()
