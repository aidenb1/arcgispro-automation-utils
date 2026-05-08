# -*- coding: utf-8 -*-
"""
Road Hierarchy Selection Tool

Use: For classifying roadways layer based on Hiearchy Model
Input: Road Feature Layer
Output: Road Feature Class with Hiearchy Field


Created by: Aiden Black

"""
import arcpy
import os

def main():
    # 1. Access script-tool parameters
    in_features  = arcpy.GetParameterAsText(0) # Input Feature Layer
    out_fc       = arcpy.GetParameterAsText(1) # Final Output Feature Class
    out_sr_text  = arcpy.GetParameterAsText(2) # Optional Coordinate System
    workspace    = arcpy.GetParameterAsText(3) # Optional Workspace

    # 2. Simplify environments
    arcpy.env.overwriteOutput = True 
    if workspace:
        arcpy.env.workspace = workspace

    arcpy.AddMessage("Initializing workspace and temporary layers...")

    # 3. Normalize inputs and temporary locations
    roads_fl = "in_roads_fl"
    arcpy.management.MakeFeatureLayer(in_features, roads_fl)
    
    # Resolve a temporary GDB location
    tmp_gdb = arcpy.env.scratchGDB or arcpy.env.workspace or os.path.dirname(out_fc)
    study_roads = os.path.join(tmp_gdb, "Study_Area_Roads")
    stats_tbl = os.path.join(tmp_gdb, "Road_Stats_Tbl")

    # 4. Handle Projection or Export
    if out_sr_text:
        arcpy.AddMessage("Projecting features to specified coordinate system...")
        out_sr = arcpy.SpatialReference()
        out_sr.loadFromString(out_sr_text)
        arcpy.management.Project(roads_fl, study_roads, out_sr)
    else:
        arcpy.AddMessage("Exporting features...")
        arcpy.management.CopyFeatures(roads_fl, study_roads)

    # 5. Stringent Prechecks
    req_fields = [f.name for f in arcpy.ListFields(study_roads)]
    if "highway" not in req_fields:
        raise ValueError("The input data is missing the required 'highway' field.")

    # 6. Resilience: Check for Shape_Length
    # If OSM data lacks Shape_Length, we create a temp field
    stats_source_field = "Shape_Length"
    if "Shape_Length" not in req_fields:
        arcpy.AddMessage("Shape_Length not found. Calculating temporary length field...")
        stats_source_field = "_tmp_len_"
        arcpy.management.AddField(study_roads, stats_source_field, "DOUBLE")
        arcpy.management.CalculateField(study_roads, stats_source_field, "!shape.length@meters!", "PYTHON3")

    # 7. Generate Statistics
    arcpy.AddMessage("Calculating summary statistics...")
    stats_fields = [[stats_source_field, s] for s in 
                    ("SUM", "MEAN", "MIN", "MAX", "RANGE", "STD", "COUNT", "MEDIAN", "VARIANCE")]
    arcpy.analysis.Statistics(study_roads, stats_tbl, stats_fields, case_field=["highway"])

    # 8. Efficient Hierarchy Update via UpdateCursor
    arcpy.AddMessage("Assigning Road Hierarchy values...")
    if "Hierarchy" not in [f.name for f in arcpy.ListFields(stats_tbl)]:
        arcpy.management.AddField(stats_tbl, "Hierarchy", "LONG")

    # Define Hierarchy Groups
    group1 = {"track", "path", "cycleway", "pedestrian", "footway", "corridor", "construction"}
    group2 = {"service", "services", "road", "living_street", "unclassified"}
    group3 = {"residential", "tertiary", "tertiary_link"}
    group4 = {"secondary", "secondary_link", "primary", "primary_link"}
    group5 = {"motorway", "motorway_link", "trunk", "trunk_link"}

    with arcpy.da.UpdateCursor(stats_tbl, ["highway", "Hierarchy"]) as cur:
        for highway_val, hierarchy_val in cur:
            h = (highway_val or "").lower()
            # Logic for assigning values 0-5
            if h in group5: val = 5
            elif h in group4: val = 4
            elif h in group3: val = 3
            elif h in group2: val = 2
            elif h in group1: val = 1
            else: val = 0
            cur.updateRow([highway_val, val])

    # 9. Final Join and Materialization
    arcpy.AddMessage("Finalizing output...")
    # Using KEEP_ALL to preserve all roads
    joined_layer = arcpy.management.AddJoin(study_roads, "highway", stats_tbl, "highway", "KEEP_ALL")
    arcpy.management.CopyFeatures(joined_layer, out_fc)

    arcpy.AddMessage("Tool completed successfully.")

# 10. Main Guard with Error Handling
if __name__ == "__main__":
    try:
        main()
    except Exception as ex:
        arcpy.AddError(str(ex))
        arcpy.AddError(arcpy.GetMessages(2))
        raise
