import time
import traceback
import logging
from pathlib import Path
from mutagen.id3 import ID3, TPUB
from mutagen.easyid3 import EasyID3

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', handlers=[logging.FileHandler("file_store.log", encoding="utf-8"), logging.StreamHandler()])

# Define the directory to watch and the history file
watch_dir = Path("./inputFolder")
history_file = Path("history.txt")

# Create the history file if it doesn't exist
history_file.touch(exist_ok=True)

# Read existing history
with history_file.open("r", encoding="utf-8") as f:
    history = set(line.strip() for line in f)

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
    # Log all files that already exist in the folder (including subfolders) at startup
    for file_path in watch_dir.rglob("*.mp3"):
        logging.info(f'{file_path} already been saved')

def process_files():
    global file_store
    for new_file_path in watch_dir.rglob("*.mp3"):
        if str(new_file_path) not in history:
            file_store.add_file(new_file_path)
            history.add(str(new_file_path))

def main():
    global file_store
    for new_file_path in file_store.new_files:
        try:
            # Extract metadata info from the file path
            parts = new_file_path.parts
            if len(parts) < 4:
                print(f"Invalid path: {new_file_path}")
                continue
            
            artist, album, album_artist = parts[-4], parts[-3], parts[-2]

            try:
                # Try loading existing tags with EasyID3
                audio = EasyID3(new_file_path)
            except:
                # Create new ID3 tags if they don't exist
                audio = ID3()
                audio.save(new_file_path)
                audio = EasyID3(new_file_path)

            # Update metadata
            audio['artist'] = artist
            audio['album'] = album
            audio['albumartist'] = album_artist
            audio['conductor'] = artist
            audio['composer'] = artist
            audio.save()

            # Update additional metadata with ID3 directly
            audio_id3 = ID3(new_file_path)
            audio_id3.add(TPUB(encoding=3, text=artist))
            audio_id3.save()

            print(f"Metadata updated for file: {new_file_path}")

            # Update the history file
            with history_file.open("a", encoding="utf-8") as f:
                f.write(f"{new_file_path}\n")
        
        except Exception as e:
            # Handle exceptions without stopping the process
            traceback.print_exc()

    # Clear the file store after processing
    file_store.clear_files()

# Log existing files at startup
log_existing_files()

# Continuous loop to watch for new files and process them
while True:
    process_files()
    if file_store.has_new_files():
        main()
    time.sleep(10)  # Sleep for 10 seconds before checking again
