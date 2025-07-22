import time
import traceback
import logging
import re
from pathlib import Path
from mutagen.id3 import ID3, APIC, TIT2, TPE1, TALB, TCOM, TPE3, TPUB
from mutagen.easyid3 import EasyID3
from pydub import AudioSegment
from mutagen.id3 import POPM


# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', handlers=[logging.FileHandler("file_store.log", encoding="utf-8"), logging.StreamHandler()])

####################### Define the directory to watch and the history file ##############################

watch_dir = Path("inputFolder") # sesuaikan dengan nama folder yang akan digunakan untuk menyimpan rekaman
history_file = Path("history.txt") # jangan dirubah

# Create the history file if it doesn't exist
history_file.touch(exist_ok=True)

####################### Create the share folder if it doesn't exist #####################################
share_dir = Path("share") # sesuaikan dengan nama folder yang akan digunakan untuk rekaman-rekaman share telegram
share_dir.mkdir(exist_ok=True) # jangan dirubah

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
        mime_type = 'image/jpeg' if image_path.suffix.lower() == '.jpg' else 'image/png'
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
    # Find an image (jpg or png) in the folder
    for image_extension in ['.jpg', '.png']:
        for image_path in folder_path.glob(f'cover{image_extension}'):
            logging.info(f'Found image: {image_path}')
            return image_path
    return None

def process_files():
    global file_store
    for new_file_path in watch_dir.rglob("*.mp3"):
        if str(new_file_path) not in history:
            file_store.add_file(new_file_path)
            history.add(str(new_file_path))

def create_lightweight_version(audio_path):
    try:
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

def main():
    global file_store
    for new_file_path in file_store.new_files:
        try:
            # Extract metadata info from the file path
            parts = new_file_path.parts
            if len(parts) < 4:
                logging.warning(f"Invalid path: {new_file_path}")
                continue
            
            # Clean number order from artist and album
            artist, album, album_artist = parts[-4], parts[-3],  parts[-2]

            # Clean title from filename
            title = clean_title(new_file_path)

            try:
                # Try loading existing tags with EasyID3
                audio = EasyID3(new_file_path)
            except Exception as e:
                # Create new ID3 tags if they don't exist
                logging.warning(f'Failed to load EasyID3 tags for {new_file_path}, creating new tags: {e}, but it just a gimmick and dont worry. Have a nice day sir!')
                audio = ID3()
                audio.save(new_file_path)
                audio = EasyID3(new_file_path)

            # Update metadata
            audio['artist'] = clean_numbers(artist)
            audio['album'] = clean_numbers(album)
            audio['albumartist'] = clean_numbers(album_artist)
            audio['title'] = title

            dkm_segment = extract_dkm_segment(album)
            audio['conductor'] = f"{dkm_segment} " if dkm_segment else "DKM Masjid Zaadul Ma'aad Balikpapan"

            audio['composer'] = "Studio Ibnul Qoyyim Balikpapan"
            audio.save(v2_version=3)

            # Example: set POPM (Popularimeter) frame
            # Email is a unique identifier, rating is 0–255, play count optional
            audio_id3 = ID3(new_file_path)
            audio_id3.add(
                POPM(email='mp3Bot@localhost', rating=128, count=0)  # rating: 1–255 (e.g. 128 = medium rating)
            )
            audio_id3.save(v2_version=3)

            # Save TPUB (publisher) using ID3 directly
            id3_tags = ID3(new_file_path)
            id3_tags.add(TPUB(encoding=3, text="Thalab Ilmu Syar'i"))
            id3_tags.save(v2_version=3)

            # Log success message when metadata editing is complete
            logging.info(f'"{new_file_path.name}" successfully edited')

            # Embed picture if it exists in the folder
            image_path = find_image_in_folder(new_file_path.parent)
            if image_path:
                audio_id3 = ID3(new_file_path)
                embed_picture(audio_id3, image_path)
                audio_id3.save(v2_version=3)
            else:
                logging.info(f'No image found in folder for {new_file_path}')
            
            # Create lightweight version of the audio file
            # create_lightweight_version(new_file_path)

            # Update the history file
            with history_file.open("a", encoding="utf-8") as f:
                f.write(f"{new_file_path}\n")
        
        except Exception as e:
            # Handle exceptions without stopping the process
            logging.error(f'Error processing file {new_file_path}: {e}')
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
