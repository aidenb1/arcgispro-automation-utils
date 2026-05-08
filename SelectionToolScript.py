#==============================================================================
# -*- coding: utf-8 -*-
# Selection Tool
# ArcGIS Pro Python Toolbox: Select features by attribute and/or by location,
# then write the selected subset to a new feature class for downstream tools.

# Works with point, line, or polygon inputs.
# Requires: ArcGIS Pro 3.x (no extensions required)

# Created by: Aiden Black

#==============================================================================

import arcpy

class Toolbox(object):
    def __init__(self):
        self.label = "Input Preparer Tools"
        self.alias = "inputprep"
        self.tools = [SelectFeaturesByAttributeOrLocation]

class SelectFeaturesByAttributeOrLocation(object):
    def __init__(self):
        self.label = "Select Features (By Attribute/Location)"
        self.description = (
            "Creates a subset feature class from an input feature class/layer using either an "
            "attribute SQL expression, a spatial relationship to a selecting feature class, or both. "
            "Supports point, line, and polygon inputs. When both methods are used, you can combine "
            "results with AND (subset) or OR (add)."
        )
        self.canRunInBackground = True

    def getParameterInfo(self):
        # 0 - Input Features
        p_in = arcpy.Parameter(
            displayName="Input Features",
            name="in_features",
            datatype=["DEFeatureClass", "GPFeatureLayer"],
            parameterType="Required",
            direction="Input"
        )

        # 1 - Selection Method
        p_method = arcpy.Parameter(
            displayName="Selection Method",
            name="selection_method",
            datatype="GPString",
            parameterType="Required",
            direction="Input"
        )
        p_method.filter.list = ["Attribute", "Location", "Both"]
        p_method.value = "Both"

        # 2 - Attribute Field (dropdown from input)
        p_field = arcpy.Parameter(
            displayName="Attribute Field",
            name="attribute_field",
            datatype="Field",
            parameterType="Optional",
            direction="Input"
        )
        p_field.category = "Attribute Selection"
        p_field.parameterDependencies = [p_in.name]

        # 3 - Operator
        p_op = arcpy.Parameter(
            displayName="Operator",
            name="attribute_operator",
            datatype="GPString",
            parameterType="Optional",
            direction="Input"
        )
        p_op.category = "Attribute Selection"
        p_op.filter.type = "ValueList"
        p_op.filter.list = ["=", "<>", ">", ">=", "<", "<=", "LIKE"]
        p_op.value = "="

        # 4 - Value (dynamic dropdown)
        p_val = arcpy.Parameter(
            displayName="Value (dynamic list from field)",
            name="attribute_value",
            datatype="GPString",
            parameterType="Optional",
            direction="Input"
        )
        p_val.category = "Attribute Selection"

        # 5 - Manual SQL where clause (Updated by SQL Builder logic)
        p_sql = arcpy.Parameter(
            displayName="Attribute Expression (SQL where clause)",
            name="where_clause",
            datatype="GPString",
            parameterType="Optional",
            direction="Input"
        )
        p_sql.category = "Attribute Selection"

        # 6 - Compound Attribute Clauses
        p_clauses = arcpy.Parameter(
            displayName="Compound Attribute Clauses (optional)",
            name="attribute_clauses",
            datatype="GPValueTable",
            parameterType="Optional",
            direction="Input"
        )
        p_clauses.category = "Attribute Selection"
        p_clauses.columns = [
            ["Field", "Field"],
            ["GPString", "Op"],
            ["GPString", "Value"],
            ["GPString", "Join (AND/OR)"]
        ]
        p_clauses.filters[1].list = ["=", "<>", ">", ">=", "<", "<=", "LIKE"]
        p_clauses.filters[3].list = ["AND", "OR"]
        
        # 7 - Selecting Features (for location)
        p_sel = arcpy.Parameter(
            displayName="Selecting Features (for location-based selection)",
            name="selecting_features",
            datatype=["DEFeatureClass", "GPFeatureLayer"],
            parameterType="Optional",
            direction="Input"
        )
        p_sel.category = "Location Selection"

        # 8 - Spatial Relationship
        p_rel = arcpy.Parameter(
            displayName="Spatial Relationship",
            name="spatial_relationship",
            datatype="GPString",
            parameterType="Optional",
            direction="Input"
        )
        p_rel.category = "Location Selection"
        p_rel.filter.list = [
            "INTERSECT", "WITHIN", "CONTAINS", "ARE_IDENTICAL_TO",
            "CROSSED_BY_THE_OUTLINE_OF", "TOUCHES", "OVERLAPS",
            "HAVE_THEIR_CENTER_IN", "SHARE_A_LINE_SEGMENT_WITH",
            "WITHIN_A_DISTANCE", "WITHIN_A_DISTANCE_GEODESIC"
        ]
        p_rel.value = "INTERSECT"

        # 9 - Search Distance
        p_dist = arcpy.Parameter(
            displayName="Search Distance",
            name="search_distance",
            datatype="GPLinearUnit",
            parameterType="Optional",
            direction="Input"
        )
        p_dist.category = "Location Selection"

        # 10 - Combine Operator
        p_combine = arcpy.Parameter(
            displayName="Combine Operator (when using Both)",
            name="combine_operator",
            datatype="GPString",
            parameterType="Optional",
            direction="Input"
        )
        p_combine.filter.list = ["AND", "OR"]
        p_combine.value = "AND"

        # 11 - Clear selection before run?
        p_clear = arcpy.Parameter(
            displayName="Clear selection before run?",
            name="clear_selection",
            datatype="GPBoolean",
            parameterType="Required",
            direction="Input"
        )
        p_clear.value = True

        # 12 - Add output to map?
        p_add_map = arcpy.Parameter(
            displayName="Add output to map?",
            name="add_to_map",
            datatype="GPBoolean",
            parameterType="Required",
            direction="Input"
        )
        p_add_map.value = True

        # 13 - Make Unique Name
        p_make_unique = arcpy.Parameter(
            displayName="Make Unique Name (recommended)",
            name="make_unique",
            datatype="GPBoolean",
            parameterType="Required",
            direction="Input"
        )
        p_make_unique.category = "Output Options"
        p_make_unique.value = True

        # 14 - Output Subset
        p_out = arcpy.Parameter(
            displayName="Output Subset Feature Class",
            name="out_feature_class",
            datatype="DEFeatureClass",
            parameterType="Required",
            direction="Output"
        )

        return [p_in, p_method, p_field, p_op, p_val, p_sql, p_clauses, p_sel, p_rel, p_dist, p_combine, p_clear, p_add_map, p_make_unique, p_out]

    def _build_where_clause(self, in_features, field_name, op, val):
        if not field_name or val is None or str(val).strip() == "":
            return ""
        fld = arcpy.AddFieldDelimiters(in_features, field_name)
        fobj = next((f for f in arcpy.ListFields(in_features) if f.name.lower() == field_name.lower()), None)
        ftype = fobj.type if fobj else "String"
        if ftype in ("String", "Guid", "Date"):
            safe = str(val).replace("'", "''")
            if op == "LIKE": return f"{fld} LIKE '%{safe}%'"
            return f"{fld} {op} '{safe}'"
        return f"{fld} {op} {val}"

    def updateParameters(self, parameters):
        # 1. SQL Builder Logic (updates index 5 based on 2, 3, 4)
        if parameters[0].value and parameters[2].value and parameters[4].value:
            if not parameters[4].hasBeenValidated:
                parameters[5].value = self._build_where_clause(parameters[0].valueAsText, parameters[2].valueAsText, parameters[3].valueAsText, parameters[4].valueAsText)

        # 2. Dynamic List for Value (Parameter 4)
        if parameters[0].value and parameters[2].value and not parameters[2].hasBeenValidated:
            try:
                uniques = set()
                cap = 200 # Threshold for dynamic dropdown
                field_name = parameters[2].valueAsText
                in_fc = parameters[0].valueAsText

                with arcpy.da.SearchCursor(in_fc, [field_name]) as cursor:
                    for row in cursor:
                        val = row[0]
                        if val is not None and val != 0:
                            uniques.add(val)
                        if len(uniques) >= cap:
                            break
                
                # If cap exceeded, set filter type to None to allow manual input
                if len(uniques) >= cap:
                    parameters[4].filter.type = None
                else:
                    parameters[4].filter.type = "ValueList"
                    parameters[4].filter.list = sorted(list(str(u) for u in uniques))
            except:
                parameters[4].filter.type = None

        # 3. Enable/Disable groups based on selection method
        method = parameters[1].valueAsText
        attr_on = method in ("Attribute", "Both")
        loc_on = method in ("Location", "Both")
        
        for idx in range(2, 7): parameters[idx].enabled = attr_on
        for idx in range(7, 10): parameters[idx].enabled = loc_on
        parameters[10].enabled = (method == "Both")

    def updateMessages(self, parameters):
        if parameters[1].value in ("Location", "Both"):
            if not parameters[7].value:
                parameters[7].setErrorMessage("Selecting Features is required for location-based selection.")
        return

    def execute(self, parameters, messages):
        # Explicit Mapping
        in_features      = parameters[0].valueAsText
        selection_method = parameters[1].valueAsText
        attr_field       = parameters[2].valueAsText
        attr_op          = parameters[3].valueAsText
        attr_val         = parameters[4].valueAsText
        where_clause     = parameters[5].valueAsText
        comp_clauses     = parameters[6].valueAsText
        selecting_feats  = parameters[7].valueAsText
        relationship     = parameters[8].valueAsText
        search_distance  = parameters[9].valueAsText
        combine_operator = parameters[10].valueAsText
        clear_before     = parameters[11].value
        add_to_map       = parameters[12].value
        make_unique      = parameters[13].value
        out_fc           = parameters[14].valueAsText

        arcpy.env.overwriteOutput = True
        
        if make_unique:
            out_fc = arcpy.CreateUniqueName(out_fc)

        in_lyr = arcpy.management.MakeFeatureLayer(in_features, "selection_lyr").getOutput(0)

        # Step 1: Attribute Selection
        start_type = "NEW_SELECTION" if clear_before else "ADD_TO_SELECTION"
        if selection_method in ("Attribute", "Both") and where_clause:
            arcpy.management.SelectLayerByAttribute(in_lyr, start_type, where_clause)

        # Step 2: Location Selection
        if selection_method in ("Location", "Both") and selecting_feats:
            loc_type = "NEW_SELECTION"
            if selection_method == "Both" or not clear_before:
                loc_type = "SUBSET_SELECTION" if combine_operator == "AND" else "ADD_TO_SELECTION"
            arcpy.management.SelectLayerByLocation(in_lyr, relationship, selecting_feats, search_distance, loc_type)

        # Step 3: Copy to permanent output
        arcpy.management.CopyFeatures(in_lyr, out_fc)

        # Step 4: Add Output to Map
        if add_to_map:
            try:
                aprx = arcpy.mp.ArcGISProject("CURRENT")
                active_map = aprx.activeMap
                active_map.addDataFromPath(out_fc)
                arcpy.AddMessage(f"Success: Layer '{out_fc}' added to map.")
            except Exception as e:
                arcpy.AddWarning(f"Layer created but could not be added to map automatically: {e}")

        arcpy.AddMessage("Tool execution complete.")
