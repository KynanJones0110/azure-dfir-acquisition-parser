import json
import sys
from pathlib import Path

# Goal: Recursively find M365 JSON logs and combine/normalize records
# for ingestion into a tool like Splunk.

# --- Input Validation ---
if len(sys.argv) < 2:
    print("Usage: python m365_parser.py <path_to_log_directory>", file=sys.stderr)
    sys.exit(1)

# Correct the typo and use Path() for platform-independent path joining
base_dir = Path(sys.argv[1])

# Define the output path using Path object joining
output_path = base_dir / "ual_combined.json"

def process_file_content(file_handle, output_handle, file_path_str):
    """Parses log records from the file handle and writes them to the output handle."""
    records_processed = 0
    # Store the original JSONDecodeError if it occurs, for later re-raising
    original_jde = None 
    
    try:
        # First attempt: Try to load the file as a single JSON array or object (Standard JSON)
        data = json.load(file_handle)
        
        # If successfully loaded, convert to a list if necessary
        entries_to_process = data if isinstance(data, list) else [data]
        
        for record in entries_to_process:
            json_string = json.dumps(record, ensure_ascii=False)
            output_handle.write(json_string + '\n')
            records_processed += 1
        
        return records_processed

    except json.JSONDecodeError as jde:
        original_jde = jde
        # If standard json.load fails, it's likely NDJSON (one object per line).
        print(f"  Attempting NDJSON fallback for: {file_path_str}", file=sys.stderr)
        
        # Rewind the file pointer to the beginning to start reading lines
        file_handle.seek(0)
        
        for line in file_handle:
            line = line.strip()
            if not line:
                continue # Skip empty lines
            
            try:
                # Use json.loads() on the individual line string
                record = json.loads(line)
                json_string = json.dumps(record, ensure_ascii=False)
                output_handle.write(json_string + '\n')
                records_processed += 1
            except json.JSONDecodeError as ndjson_err:
                print(f"  Warning: Skipping malformed line in NDJSON fallback: {ndjson_err}", file=sys.stderr)
                # Continue processing subsequent lines even if one line is bad
        
        # If records were processed in the fallback, return the count
        if records_processed > 0:
            return records_processed
        
        # If no records processed even with fallback, raise the original error
        # This triggers the UNRECOVERABLE error message in the main loop
        raise original_jde


try:
    # --- FIX: Changed mode from "a" (append) to "w" (write/overwrite) ---
    # This prevents fragments from a previous interrupted run from corrupting the start of the new file.
    with output_path.open("w", encoding="utf-8") as out:
        
        # 1. Create the generator of all JSON files recursively
        all_json_files = base_dir.rglob('**/*.json')
        # 2. Filter out the output file itself (necessary even with "w" for the filter logic)
        pathlist = [p for p in all_json_files if p != output_path]
        
        # Iterate over every JSON file found
        for path in pathlist:
            path_in_str = str(path)
            
            try:
                # Open the input file in text mode for both parsing methods
                with path.open('r', encoding='utf-8') as f:
                    records_written = process_file_content(f, out, path_in_str)
                    if records_written > 0:
                        print(f"  Successfully processed {records_written} records from {path_in_str}", file=sys.stderr)
                        # Immediately flush the output buffer to minimize data loss if terminated
                        out.flush() 

            except json.JSONDecodeError as jde:
                # --- FINALIZED ERROR HANDLING ---
                print(f"Warning: Skipping file due to UNRECOVERABLE JSON error: {path_in_str}", file=sys.stderr)
                print(f"  Details: {jde}", file=sys.stderr)
                
                # Print the head of the file for manual inspection
                try:
                    with path.open('r', encoding='utf-8', errors='ignore') as check_f:
                        head = [next(check_f) for x in range(5)]
                        print("  File Head (first 5 lines):", file=sys.stderr)
                        for line in head:
                            print(f"    {line.strip()[:100]}...", file=sys.stderr)
                except Exception:
                    pass
                
                continue # Skip to the next file
            
except Exception as ex:
    # Ensure errors are printed to standard error, separate from log data
    print(f"Fatal Error: {ex}", file=sys.stderr)
    sys.exit(1)