"""
Parser module for reading CSV/Excel booking data files.
Converts uploaded files into pandas DataFrames for TABLE 1: Booking_Data.
"""
import pandas as pd
from io import BytesIO, StringIO
from typing import Tuple, List
import sys


def parse_booking_file(uploaded_file) -> Tuple[pd.DataFrame, List[str]]:
    """
    Parse an uploaded CSV or Excel file into a pandas DataFrame.
    
    Args:
        uploaded_file: Streamlit UploadedFile object (CSV or Excel)
    
    Returns:
        Tuple of (DataFrame, List of error messages)
        - DataFrame contains the parsed booking data (TABLE 1)
        - Error list is empty if parsing succeeded, otherwise contains error descriptions
    """
    errors = []
    df = pd.DataFrame()
    
    # Increase recursion limit temporarily for complex files
    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(10000)
    
    try:
        # Determine file type from extension
        filename = uploaded_file.name.lower()
        
        # Read file content into bytes first to avoid stream issues
        file_content = uploaded_file.read()
        uploaded_file.seek(0)  # Reset file pointer
        
        if filename.endswith('.csv'):
            # Read CSV file from bytes
            df = pd.read_csv(BytesIO(file_content))
        elif filename.endswith(('.xlsx', '.xls')):
            # Read Excel file from bytes
            df = pd.read_excel(BytesIO(file_content), engine='openpyxl')
        else:
            errors.append(f"Unsupported file format: {filename}. Please upload CSV or Excel (.xlsx/.xls) files.")
            return df, errors
        
        # Basic validation
        if df.empty:
            errors.append("The uploaded file is empty.")
            return df, errors
        
        # Check for required columns (based on PRD sample data)
        # We don't enforce all columns, but log if key columns are missing
        key_columns = ['onward_flight_no', 'search_requestid']
        missing_columns = [col for col in key_columns if col not in df.columns]
        
        if missing_columns:
            errors.append(f"Warning: Missing expected columns: {', '.join(missing_columns)}. "
                         "The transformation step may fail without 'onward_flight_no'.")
        
        # Clean column names (strip whitespace)
        df.columns = df.columns.str.strip()
        
    except Exception as e:
        errors.append(f"Error parsing file: {str(e)}")
    finally:
        # Restore original recursion limit
        sys.setrecursionlimit(old_limit)
    
    return df, errors
