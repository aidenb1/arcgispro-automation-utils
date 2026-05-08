import arcpy

master_layer = "MasterOrthoLidar_20230929"
csv_table = "subdirectories.csv"
search_field = "File_Path"
master_field = "filepath"

# 1. Max Speed - Load Master paths into one giant block of text
print("Loading Master Index...")
master_data = "\n".join([row[0].lower() for row in arcpy.da.SearchCursor(master_layer, [master_field]) if row[0]])

missing_folders = []
found_count = 0

print("Searching for matches...")

with arcpy.da.SearchCursor(csv_table, [search_field]) as cursor:
    for row in cursor:
        if not row[0]: continue
        
        full_path = row[0].lower()
        parts = full_path.split('\\')
        
        # Search anything after the Drive letter
        match_found = False
        
        # Check the last two segments of CSV path
        search_segments = [p for p in parts if len(p) > 3 and p not in ['lidarorthos', 'orthos']]
        
        for segment in search_segments:
            if segment in master_data:
                match_found = True
                break
        
        if match_found:
            found_count += 1
        else:
            missing_folders.append(row[0])

# 2. Results
missing_folders.sort()
print(f"--- AUDIT Results ---")
print(f"Matches found: {found_count}")
print(f"Folders with NO overlapping text: {len(missing_folders)}")
print("-" * 30)

if missing_folders:
    for f in missing_folders[:20]:
        print(f"NO MATCH: {f}")

import pandas as pd

# Convert missing list to a DataFrame
df_missing = pd.DataFrame(missing_folders, columns=['Missing_Folder_Path'])

# Export to project folder
output_path = r'*enter_path_here*/MasterOrthoLiDAR_Audit.csv' 
df_missing.to_csv(output_path, index=False)

print(f"Success! {found_count} true gaps exported to {output_path}")


