import os
import time
import pathlib
import streamlit as st
from mutagen.mp3 import MP3
from mutagen.id3 import ID3, TIT2, TPE1, TALB

# Function to modify audio metadata
def modify_metadata(audio_file, title, artist, album):
    try:
        # Open the audio file with Mutagen
        audio = MP3(audio_file, ID3=ID3)
        
        # Add/modify ID3 tags
        audio["TIT2"] = TIT2(encoding=3, text=title)  # Title
        audio["TPE1"] = TPE1(encoding=3, text=artist)  # Artist
        audio["TALB"] = TALB(encoding=3, text=album)  # Album
        
        # Save changes to the file
        audio.save()
        st.success(f"Metadata for {audio_file} updated successfully!")
    except Exception as e:
        st.error(f"Failed to update metadata for {audio_file}: {e}")

# Function to watch the folder periodically and only modify new audio files
def watch_folder_periodically(folder_path, title, artist, album, watcher_info):
    already_seen = set()  # Set to track files we've already processed
    
    watcher_info.info(f"Started watching {folder_path} for new MP3 files...")
    
    while True:
        try:
            # List all files in the folder
            files = pathlib.Path(folder_path).glob("*.mp3")
            for file in files:
                # Check if file is new (hasn't been processed before)
                if file not in already_seen:
                    modify_metadata(file, title, artist, album)
                    already_seen.add(file)  # Add the file to the set of processed files
            
            time.sleep(5)  # Check every 5 seconds for new files
        except Exception as e:
            watcher_info.error(f"Error while watching folder: {e}")
            break

# Set up Streamlit UI
def run_streamlit_ui():
    st.title("Audio Metadata Modifier")

    # Input fields for user metadata
    title = st.text_input("Title")
    artist = st.text_input("Artist")
    album = st.text_input("Album")
    folder_path = st.text_input("Folder Path", value="C:/path/to/your/folder")  # Add default folder path here

    if not title or not artist or not album or not folder_path:
        st.warning("Please fill in all metadata fields and folder path")
        return

    # Check if the folder exists
    if not os.path.isdir(folder_path):
        st.error(f"Invalid folder path: {folder_path}")
        return

    # Create a placeholder for status messages
    watcher_info = st.empty()

    # Start folder monitoring with the given metadata inputs
    if st.button("Start Watching Folder"):
        # Start the folder watching in a separate thread (without threading issues)
        watch_folder_periodically(folder_path, title, artist, album, watcher_info)

# Run Streamlit app
if __name__ == "__main__":
    run_streamlit_ui()
