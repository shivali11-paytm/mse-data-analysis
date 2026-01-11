# MSE Data Analysis Application

**Multi-Supplier Engine: Search Data Analysis Tool**

A Streamlit application for processing flight booking data through three transformation stages, enabling analysis of multi-supplier pricing data.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Data Flow](#data-flow)
- [Installation](#installation)
- [Usage](#usage)
- [Data Model](#data-model)
- [Project Structure](#project-structure)

---

## Overview

This application processes flight booking data by:

1. **Uploading** booking data from CSV/Excel files
2. **Linking** JSON search data to individual booking rows
3. **Transforming** linked data by expanding price arrays into separate rows
4. **Exporting** the final transformed data to CSV/Excel

The tool is designed for local use with no external database dependencies—all data is processed in-memory using pandas DataFrames.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        STREAMLIT UI LAYER                          │
├─────────────────┬─────────────────┬─────────────────┬──────────────┤
│  File Upload    │  Data Tables    │  CTAs           │  Downloads   │
│  (CSV/Excel)    │  (DataFrames)   │  (SUBMIT/       │  (CSV/Excel) │
│                 │                 │   TRANSFORM)    │              │
└────────┬────────┴────────┬────────┴────────┬────────┴──────┬───────┘
         │                 │                 │               │
         ▼                 ▼                 ▼               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      SESSION STATE (DATA LAYER)                     │
├─────────────────┬─────────────────┬─────────────────┬──────────────┤
│  booking_data   │ search_data_map │booking_search_  │mse_prejarvis_│
│  (TABLE 1)      │ (Dict[idx,JSON])│data (TABLE 2)   │booking (T3)  │
└────────┬────────┴────────┬────────┴────────┬────────┴──────┬───────┘
         │                 │                 │               │
         ▼                 ▼                 ▼               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     TRANSFORMATION LAYER                            │
├─────────────────┬─────────────────┬─────────────────────────────────┤
│  parser.py      │  linker.py      │  expander.py                    │
│  (CSV→DataFrame)│  (JSON→TABLE 2) │  (TABLE 2→TABLE 3)              │
└─────────────────┴─────────────────┴─────────────────────────────────┘
```

---

## Data Flow

### Stage 1: Upload Booking Data → TABLE 1

```
CSV/Excel File ──► parse_booking_file() ──► TABLE 1: Booking_Data
                                            (pandas DataFrame)
```

- User uploads CSV or Excel file containing booking records
- File is parsed into a pandas DataFrame
- Stored in `st.session_state.booking_data`

### Stage 2: Link Search Data → TABLE 2

```
TABLE 1          ┐
                 ├──► link_search_data() ──► TABLE 2: Booking_Search_Data
JSON Files (per  │                           (DataFrame + search_data column)
row)             ┘
```

- User uploads JSON files for individual booking rows
- JSONs stored in `st.session_state.search_data_map[row_index]`
- SUBMIT CTA merges JSONs into TABLE 1, creating TABLE 2

### Stage 3: Transform Data → TABLE 3

```
TABLE 2 ──► expand_price_rows() ──► TABLE 3: MSE_PreJarvis_Booking
            │
            ├─ For each row:
            │   1. Read onward_flight_no
            │   2. Lookup key in search_data JSON
            │   3. Extract price[] array
            │   4. Create N rows (N = len(price))
            │
            └─ Each new row has:
               - All original booking columns
               - 12 price-level columns appended
```

**Price Columns Extracted:**
| Column | Description |
|--------|-------------|
| provider | Price provider name |
| partner | Partner identifier |
| base_fare | Base fare amount |
| total_tax | Total tax amount |
| display_price | Final display price |
| fare_sub_type | Fare subtype (REGULAR/DISCOUNT) |
| fare_product | Fare product category |
| onward_partner | Partner for onward journey |
| return_partner | Partner for return journey |
| flightid | Unique flight identifier |
| priceid | Unique price identifier |
| solutionId | Solution identifier |

### Stage 4: Export Results

```
TABLE 3 ──► CSV Download
        └─► Excel Download
```

---

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Setup

1. **Clone or navigate to the project directory:**
   ```bash
   cd /path/to/mse-data-analysis
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On macOS/Linux
   # or
   venv\Scripts\activate     # On Windows
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## Usage

### Running the Application

```bash
streamlit run app.py
```

The application will open in your default browser at `http://localhost:8501`.

### Step-by-Step Guide

#### Step 1: Upload Booking Data

1. Navigate to the **"1. Upload Data"** tab
2. Click **"Browse files"** and select your CSV or Excel file
3. The data will be displayed in a table view
4. Check the column information to verify the upload

#### Step 2: Link Search Data

1. Navigate to the **"2. Link Search Data"** tab
2. Select a row index using the number input
3. Upload the corresponding JSON file for that row
4. Repeat for all rows that need search data
5. Use the **"Bulk View"** tab to see upload status for all rows
6. Click **"SUBMIT"** to create TABLE 2

#### Step 3: Transform Data

1. Navigate to the **"3. Transform"** tab
2. Review the rows ready for transformation
3. Click **"TRANSFORM"** to expand price arrays
4. Check warnings/errors for any rows that couldn't be transformed

#### Step 4: Export Results

1. Navigate to the **"4. Export"** tab
2. Review the final TABLE 3 data
3. Click **"Download as CSV"** or **"Download as Excel"**

### Sidebar Features

- **Pipeline Stages:** Visual indicator of completed stages
- **Reset Application:** Clear all data and start over
- **Data Summary:** Real-time metrics for each table

---

## Data Model

### TABLE 1: Booking_Data

Source: Uploaded CSV/Excel file

Contains booking-level columns such as:
- `booking_date`, `created_at`, `updated_at`
- `customer_id`, `order_id`, `item_id`
- `onward_flight_no` (critical for transformation)
- `route`, `travel_date`, `cabin_class`
- `base_fare`, `total_airfare`, etc.

### TABLE 2: Booking_Search_Data

Source: TABLE 1 + linked JSON files

Same columns as TABLE 1, plus:
- `search_data` (serialized JSON string)

### TABLE 3: MSE_PreJarvis_Booking

Source: Transformed from TABLE 2

Same columns as TABLE 1 (excluding `search_data`), plus 12 price columns.

**Row Expansion:** If a booking has 4 price entries in its search_data JSON, it becomes 4 rows in TABLE 3.

---

## Project Structure

```
mse-data-analysis/
├── app.py                      # Main Streamlit application
│                               # - UI rendering
│                               # - Session state management
│                               # - CTA handlers
│
├── transformations/
│   ├── __init__.py            # Module exports
│   ├── parser.py              # parse_booking_file()
│   │                          # Reads CSV/Excel → DataFrame
│   ├── linker.py              # link_search_data()
│   │                          # Merges JSON into DataFrame
│   └── expander.py            # expand_price_rows()
│                              # Expands 1 row → N rows
│
├── utils/
│   ├── __init__.py            # Module exports
│   └── validators.py          # Validation functions
│                              # - validate_json_structure()
│                              # - validate_booking_data()
│                              # - parse_json_file()
│
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

---

## Error Handling

The application surfaces errors at multiple levels:

1. **File Parsing Errors:** Invalid file format, empty files
2. **JSON Validation Warnings:** Missing `price[]` arrays, invalid structure
3. **Transformation Errors:** Missing `onward_flight_no`, key not found in JSON

Errors are displayed in the UI via `st.warning()` and `st.error()` components. The transformation continues for valid rows even if some rows have errors.

---

## Troubleshooting

### "onward_flight_no not found in search_data"

The flight key in your JSON doesn't match the `onward_flight_no` value in the booking data. Ensure exact match (case-sensitive).

### Empty TABLE 3 after transformation

Check that:
1. Your JSON files have the correct structure with `price[]` arrays
2. The flight keys in JSON match the `onward_flight_no` values
3. The `price[]` arrays are not empty

### File upload not working

Ensure your file is:
- CSV (`.csv`) or Excel (`.xlsx`, `.xls`)
- Not password protected
- UTF-8 encoded (for CSV)

---

## License

Internal use only.

