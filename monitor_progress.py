"""
Monitor the progress of the 1000 SKU test
"""

import time
import os

log_file = "/Users/divyanshtiwari/.cursor/projects/Users-divyanshtiwari-Desktop-Catalog-cleanup-Taxonomy-cleanup-27Feb/terminals/620100.txt"

print("Monitoring 1000 SKU Test Progress...")
print("Press Ctrl+C to stop monitoring\n")

last_size = 0
while True:
    try:
        if os.path.exists(log_file):
            # Read last 30 lines
            with open(log_file, 'r') as f:
                lines = f.readlines()
                
            # Check file size change
            current_size = len(lines)
            if current_size > last_size:
                # Show new lines
                new_lines = lines[last_size:]
                for line in new_lines[-10:]:  # Show last 10 new lines
                    line = line.strip()
                    if line and not line.startswith('---') and 'RuntimeWarning' not in line and 'ret = a' not in line:
                        print(line)
                last_size = current_size
            
            # Check for completion
            if any('FINAL SUMMARY' in line or 'TEST COMPLETE' in line for line in lines[-20:]):
                print("\n✅ Test appears to be complete!")
                break
        
        time.sleep(5)
        
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped.")
        break
    except Exception as e:
        print(f"Error: {e}")
        time.sleep(5)
