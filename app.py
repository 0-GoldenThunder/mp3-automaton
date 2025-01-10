# pip install streamlit

import streamlit as st

# pip install watchdog mutagen

import os
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from mutagen.easyid3 import EasyID3
from mutagen.mp3 import MP3

class MyHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if event.is_directory:
            return
        if event.src_path.endswith(".mp3"):
            self.modify_metadata(event.src_path)

    def modify_metadata(self, file_path):
        audio = MP3(file_path, ID3=EasyID3)
        audio["artist"] = "Your Artist Name"
        audio["album"] = "Your Album Name"
        audio.save()

def start_watching(path):
    event_handler = MyHandler()
    observer = Observer()
    observer.schedule(event_handler, path, recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()

if __name__ == "__main__":
    st.title("MP3 Metadata Modifier")
    folder_path = st.text_input("Enter the folder path to watch", "")
    save_button = st.button("Save")

    if save_button and folder_path:
        if os.path.exists(folder_path):
            st.success(f"Watching folder: {folder_path}")
            start_watching(folder_path)
        else:
            st.error("Invalid path. Please enter a valid folder path.")
