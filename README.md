# ArcGIS Pro Automation Utilities

A collection of high-performance Python scripts and tools designed to automate repetitive geoprocessing, cartographic workflows, and enterprise data management within **ArcGIS Pro**. 

These tools move workflows away from manual GUI interaction toward **scalable, script-based pipelines**, reducing human error and processing time.

---

## 🛠️ Key Utilities

### 1. Dynamic Map Inset Listener (`ZoomInsetPOI.py`)
A Python listener that interacts with the **ArcGIS Pro Map Series API** to automate cartographic consistency.
* **The Problem:** Manual adjustment of inset maps for hundreds of Map Series pages is time-consuming and inconsistent.
* **The Solution:** This script listens for page changes and automatically zooms a secondary map frame to the current Point of Interest (POI).
* **Key Logic:** Utilizes a per-feature `Buffer_m` attribute to control zoom scales dynamically, ensuring that features of different sizes are always centered and appropriately scaled.

### 2. High-Speed Enterprise Data Auditor (`MasterOrthoLiDAR_Audit.py`)
Optimized for auditing vast directories of remote sensing data (Orthophotos and LiDAR) across enterprise server structures.
* **Performance Engineering:** Rather than traditional slow crawling, this script loads master paths into memory for rapid pattern matching and string analysis.
* **Utility:** Identifies missing data segments, schema inconsistencies, and path mismatches across thousands of subdirectories.

### 3. Road Hierarchy Classifier (`CNV_Roads_Hierarchy_Script_Tool.py`)
Automates the classification of roadway datasets into a standardized hierarchy model (Classes 0–5).
* **Feature Engineering:** Uses relational logic and dictionary-based grouping to map diverse `highway` tags (from OSM or municipal sources) to a functional hierarchy.
* **Scalability:** Designed as an ArcGIS Pro Script Tool to allow non-technical users to standardize large roadway datasets for downstream network analysis.

### 4. Multi-Criteria Selection Engine (`SelectionToolScript.py`)
A modular component for Python Toolboxes (PYT) that streamlines data preparation.
* **Automated SQL Builder:** Dynamically generates SQL queries from user-defined parameters to minimize syntax errors.
* **Chaining Capability:** Features automated unique naming and "Add to Map" booleans to facilitate rapid iterative testing and tool chaining.

---

## 💻 Tech Stack
* **Language:** Python 3.x
* **Core Library:** ArcPy (Mapping, Data Access, Management)
* **Supporting Libraries:** OS, Pandas, NumPy
* **Software:** ArcGIS Pro 3.x+

## 🚀 Professional Standards
* **Clean Code:** Each script follows **PEP 8** standards with clear docstrings and modular function design.
* **Error Handling:** Implements `try-except` blocks and `arcpy.AddError` for graceful failures in a production environment.
* **Optimized I/O:** Uses memory workspaces (`memory\`) for temporary geoprocessing to maximize speed and minimize disk clutter.

---
*Developed by **Aiden Black** as part of professional practicum and technical development at **KWL** and **BCIT**.*
