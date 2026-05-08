
#============================================================================================================================
# Created by: Aiden Black
#============================================================================================================================
# Purpose:
#         - Automatically zooms inset map frame (Map Landscape Inset) 
#           to the POIs (Label) corresponding to the current Map Series page.
#         - Uses a per-POI buffer (Buffer_m) to control zoom scale.
#============================================================================================================================
# Use:
#         - Buffer_m field controls zoom distance per POI; smaller buffer = larger scale.
#         - Handles special characters in page names automatically.
#         - Only affects inset map frame.
#       
#============================================================================================================================

import arcpy

def zoom_inset_to_current_page(poi_layer, layout_name):
    """
    Zoom the inset map frame to POIs matching the current Map Series page.
    poi_layer: Feature Layer parameter from script tool.
    """

    aprx = arcpy.mp.ArcGISProject("CURRENT")
    layout = aprx.listLayouts(wildcard=layout_name)[0] 
    arcpy.AddMessage(f"Layout Name: {layout_name}")

    # Map Series check
    map_series = layout.mapSeries
    if not map_series:
        arcpy.AddError("No Map Series found in layout.")
        return

    # Current page name
    page_name = map_series.pageRow.Label
    arcpy.AddMessage(f"Current Map Series page: {page_name}")

    # Inset map frame
    try:
        map_frame = layout.listElements("MAPFRAME_ELEMENT", "Map Landscape Inset")[0]
    except IndexError:
        arcpy.AddError("MapFrame 'Map Landscape Inset' not found in layout.")
        return
    
    #Escape single quotes for SQL
    safe_page_name = page_name.replace("'", "''")

    # Select features matching page
    arcpy.management.SelectLayerByAttribute(
        poi_layer, "NEW_SELECTION", f"Label = '{safe_page_name}'"
    )

    count = int(arcpy.management.GetCount(poi_layer)[0])
    if count == 0:
        arcpy.AddWarning(f"No POIs found for page: {page_name}")
        return

    # Get first selected point and read its buffer
    buffer_size = 800  # default buffer
    x = y = None #initialize
    with arcpy.da.SearchCursor(poi_layer, ["SHAPE@XY", "Buffer_m"]) as cursor:
        for row in cursor:
            x, y = row[0]
            # If Buffer_m exists and is not None, use it
            if row[1] not in [None, 0]:
                buffer_size = row[1]
            break  # only first matching point
    
    # Safety check
    if x is None or y is None:
        arcpy.AddWarning(f"No selected features found for page '{page_name}'. Cannot set extent.")
        return
    
    # Create extent around the point
    extent = arcpy.Extent(
        x - buffer_size,
        y - buffer_size,
        x + buffer_size,
        y + buffer_size
    )

    # Zoom inset map frame
    map_frame.camera.setExtent(extent)

    arcpy.AddMessage(f"Inset map zoomed to {count} POIs for page: {page_name}")


if __name__ == "__main__":
    poi_layer = arcpy.GetParameterAsText(0)
    layout_name = arcpy.GetParameterAsText(1)
    zoom_inset_to_current_page(poi_layer, layout_name)
