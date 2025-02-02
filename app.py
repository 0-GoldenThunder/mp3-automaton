import traceback
from pathlib import Path
from pydirwatch import listen

# Define the directory to watch and the history file
watch_dir = Path("./inputFolder")
history_file = Path("history.txt")

# Create the history file if it doesn't exist
history_file.touch(exist_ok=True)

# Read existing history
with history_file.open("r") as f:
    history = set(line.strip() for line in f)

for new_file_path in listen(watch_dir, history_paths=history, pattern="*.txt"):
    try:
        # DO STUFF with new_file_path
        print(f"New file detected: {new_file_path}")
        
        # ADD to history if successful
        history.add(str(new_file_path))
        
        # Update the history file
        with history_file.open("a") as f:
            f.write(f"{new_file_path}\n")
    
    except Exception:
        # For use cases such as writing to database often exceptions 
        # should be handled without raising exceptions and stopping python process.
        traceback.print_exc()