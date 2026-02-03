import os
import hashlib
import shutil
from pathlib import Path
import ctypes
import string

def get_drives():
    """Get all lettered drives on Windows."""
    drives = []
    bitmask = ctypes.windll.kernel32.GetLogicalDrives()
    for letter in string.ascii_uppercase:
        if bitmask & 1:
            drives.append(f"{letter}:\\")
        bitmask >>= 1
    return drives

def get_file_hash(filepath, block_size=65536):
    """Calculate MD5 hash of a file."""
    hasher = hashlib.md5()
    try:
        with open(filepath, 'rb') as f:
            buf = f.read(block_size)
            while len(buf) > 0:
                hasher.update(buf)
                buf = f.read(block_size)
        return hasher.hexdigest()
    except (PermissionError, OSError):
        return None

def find_and_move_duplicates(target_dir):
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)
        print(f"Created target directory: {target_dir}")

    drives = get_drives()
    print(f"Detected drives: {', '.join(drives)}")

    # Step 1: Group by size (fastest filter)
    size_map = {}
    
    # System directories to skip
    skip_dirs = {
        '$Recycle.Bin', 'System Volume Information', 'Windows', 'Program Files', 
        'Program Files (x86)', 'AppData', '.git', 'node_modules'
    }

    print("Scanning volumes... this may take a while.")
    for drive in drives:
        print(f"Scanning drive {drive}...")
        for root, dirs, files in os.walk(drive):
            # Skip system/unwanted directories
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            
            for filename in files:
                filepath = os.path.join(root, filename)
                try:
                    # Filter out the target directory itself to avoid recursive loops
                    if os.path.abspath(target_dir) in os.path.abspath(filepath):
                        continue
                        
                    file_size = os.path.getsize(filepath)
                    if file_size == 0:
                        continue # Skip empty files
                    
                    if file_size not in size_map:
                        size_map[file_size] = []
                    size_map[file_size].append(filepath)
                except (PermissionError, OSError):
                    continue

    # Step 2: For sizes with >1 file, check hashes
    duplicates_to_move = []
    hash_map = {}

    print("Comparing files with identical sizes...")
    for size, paths in size_map.items():
        if len(paths) < 2:
            continue
        
        # We have potential duplicates
        for path in paths:
            file_hash = get_file_hash(path)
            if file_hash:
                if file_hash not in hash_map:
                    hash_map[file_hash] = path # This is the first occurrence (we keep it)
                else:
                    # This is a duplicate!
                    duplicates_to_move.append((path, file_hash))

    # Step 3: Move duplicates
    print(f"Found {len(duplicates_to_move)} duplicate files.")
    
    log_file_path = os.path.join(target_dir, "move_log.txt")
    moved_count = 0
    
    with open(log_file_path, "a", encoding="utf-8") as log_file:
        for file_path, f_hash in duplicates_to_move:
            try:
                filename = os.path.basename(file_path)
                # Create a unique name to avoid collisions in the target folder
                base, ext = os.path.splitext(filename)
                new_name = f"{base}_{f_hash[:8]}{ext}"
                dest_path = os.path.join(target_dir, new_name)
                
                # If still exists (unlikely with hash prefix but possible)
                counter = 1
                while os.path.exists(dest_path):
                    dest_path = os.path.join(target_dir, f"{base}_{f_hash[:8]}_{counter}{ext}")
                    counter += 1
                
                # Log the move
                log_entry = f"MOVED: {file_path} -> {dest_path}\n"
                print(f"Moving: {file_path}")
                shutil.move(file_path, dest_path)
                log_file.write(log_entry)
                moved_count += 1
            except Exception as e:
                error_msg = f"ERROR: Failed to move {file_path}: {e}\n"
                print(error_msg)
                log_file.write(error_msg)

    print(f"\nTask Complete!")
    print(f"Total duplicates moved: {moved_count}")
    print(f"Log file created at: {log_file_path}")
    print(f"Files are located in: {target_dir}")

if __name__ == "__main__":
    # Define target directory
    target = r"D:\AI_APP\DuplicateFile\Collected_Duplicates"
    find_and_move_duplicates(target)
