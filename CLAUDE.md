# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ezReport is a desktop application for extracting internal forces from SAP2000 structural analysis software and generating calculation reports with Mathcad Prime. It provides both online (COM API) and offline (CSV parsing) modes for data extraction.

## Commands

### Run the Application
```bash
python main.py
```

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run Tests
```bash
# Run specific test file
python test_sap2000_connect.py
python test_mathcad_connection.py
python test_groups_ez.py
```

## Architecture

### Layer Structure

```
ezReport/
├── core/           # Business logic and external interfaces
├── models/         # Data structures and state management
└── ui/             # PySide6 GUI components
```

### Core Modules

**SAP2000 Integration** (`core/sap2000_*.py`):
- `sap2000_interface.py` - COM API connection to SAP2000 for online mode
- `sap2000_csv_parser.py` - SQLite-based parser for offline CSV files
- `sap2000_group_extractor.py` - Extract forces by Group/Section/ElementType
- `sap2000_exporter.py` - Automated data export from SAP2000 models
- `sap2000_export_worker.py` - Subprocess worker for COM thread safety

**Mathcad Integration** (`core/mathcad_interface.py`):
- COM API wrapper for Mathcad Prime
- Supports both MathcadPy and win32com backends
- Input/output variable management

### Models

**Data Types** (`models/data_types.py`):
- `FrameForce` - Member internal forces (axial, shear, moment, torsion)
- `NodeForce` - Joint reactions
- `JointLoad` - Joint load assignments

**Variable Mapping** (`models/mathcad_variable_manager.py`):
- Maps internal variable names to Mathcad template aliases
- See `VARIABLE_MAPPING.md` for complete mapping reference

### UI Structure

**Main Window** (`ui/main_window.py`):
- Tab-based interface with 6 tabs: Project Info, SAP2000 Data, Data Viewer, Mathcad Settings, Report Generation, Quick Verification
- Uses QThread workers for long-running operations to prevent UI freeze

**Key UI Components**:
- `group_selector.py` - Group/ElementType/Section multi-selectors
- `load_case_selector.py` - Load case selection
- `data_viewer_tab.py` - Force data review and filtering

## Data Flow

### Online Mode (COM API)
1. User selects SAP2000 model file (.sdb)
2. Application launches SAP2000 via COM, opens model
3. Exports tables to CSV via `DatabaseTables.GetTableForDisplayCSVFile()`
4. CSV files parsed into SQLite for fast queries

### Offline Mode (CSV Parsing)
1. User provides folder with pre-exported CSV files
2. `SAP2000CSVParser` ingests CSVs into SQLite database
3. Creates indexes for fast Group/Section/LoadCase queries
4. Persists SQLite cache for instant subsequent loads

### Force Extraction
1. User selects Groups, ElementTypes (Frame/Joint), Sections, LoadCases
2. `SAP2000GroupExtractor` queries SQLite for matching records
3. Optional coordinate filtering for joints
4. Results displayed in Data Viewer tab

### Mathcad Report Generation
1. User connects to Mathcad Prime, opens template (.mcdx)
2. Application reads input/output variable aliases from template
3. User maps extracted forces to input variables
4. Application sets values via COM, triggers calculation
5. Output variables retrieved and displayed

## Key Patterns

### COM Thread Safety
COM objects cannot be used across threads. The application uses:
- `QThread` workers in `main_window.py` for UI responsiveness
- `sap2000_export_worker.py` subprocess for isolated COM operations
- JSON-based IPC between main process and worker subprocess

### SQLite Caching
`SAP2000CSVParser` creates `ezReport_fast_cache.sqlite3` in the CSV directory:
- Persists between sessions for instant reload
- Automatically rebuilds if corrupted or missing tables
- Stores: GroupAssignments, FrameSectionAssignments, ElementForces, JointReactions, Connectivity, JointCoordinates, JointLoadAssignments

### CSV File Matching
The parser uses fuzzy matching to find SAP2000 exported files:
```python
# Example: matches "Element Forces - Frames.csv"
frame_force_csv = self._find_best_match(csv_files, ["Element", "Force", "Frame"])
```

### Variable Mapping Convention
- Internal names: lowercase with underscores (`major_moment`)
- Mathcad aliases: PascalCase or custom (`Mmajor`)
- Use `variable_manager.map_internal_to_mathcad()` for conversion

## External Dependencies

- **SAP2000**: Must be installed for COM API access. Uses `CSI.SAP2000.API.SapObject` ProgID.
- **Mathcad Prime**: Required for report generation. Uses `MathcadPrime.Application` ProgID.
- **PySide6**: Qt-based GUI framework
- **pywin32/comtypes**: COM automation libraries

## Important Notes

### SAP2000 API
- Always check `is_connected` before API calls
- Use `time.sleep()` after `ApplicationStart()` to wait for initialization
- Path encoding issues on Windows: use `os.path.abspath()` and forward slashes

### Mathcad API
- Supports both `MathcadPy` and `win32com` backends
- Call `calculate()` after setting inputs before reading outputs
- Units must match template definitions

### Data Extraction
- Frame forces include: P (axial), V2/V3 (shear), T (torsion), M2/M3 (moment)
- Joint reactions include: F1/F2/F3 (forces), M1/M2/M3 (moments)
- Load cases are extracted from model's `LoadCases.GetNameList()`
