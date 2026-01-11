"""
Linker module for attaching search_data JSON to booking rows.
Creates TABLE 2: Booking_Search_Data by merging uploaded JSONs with TABLE 1.
"""
import pandas as pd
import json
from typing import Dict, Tuple, List, Any


def link_search_data(
    booking_df: pd.DataFrame, 
    search_data_map: Dict[int, Any]
) -> Tuple[pd.DataFrame, List[str]]:
    """
    Link search_data JSON objects to their corresponding booking rows.
    
    Args:
        booking_df: DataFrame containing TABLE 1 (Booking_Data)
        search_data_map: Dictionary mapping row indices to parsed JSON objects
    
    Returns:
        Tuple of (DataFrame, List of error messages)
        - DataFrame is TABLE 2 (Booking_Search_Data) with 'search_data' column added
        - Error list contains any issues encountered during linking
    
    Transformation Logic:
        - For each row index in search_data_map, the JSON is serialized to string
          and stored in a new 'search_data' column
        - Rows without search_data will have None in the 'search_data' column
    """
    errors = []
    
    # Create a copy to avoid modifying the original
    result_df = booking_df.copy()
    
    # Initialize the search_data column with None
    result_df['search_data'] = None
    
    # Link each uploaded JSON to its row
    for row_idx, json_obj in search_data_map.items():
        if row_idx < 0 or row_idx >= len(result_df):
            errors.append(f"Invalid row index {row_idx}: out of bounds")
            continue
        
        try:
            # Store the JSON as a serialized string for the DataFrame
            # We keep the original object in the map for transformation
            json_str = json.dumps(json_obj)
            result_df.at[row_idx, 'search_data'] = json_str
        except (TypeError, ValueError) as e:
            errors.append(f"Row {row_idx}: Failed to serialize JSON - {str(e)}")
    
    # Log summary
    linked_count = result_df['search_data'].notna().sum()
    total_count = len(result_df)
    
    if linked_count == 0:
        errors.append("No search data was successfully linked to any rows.")
    
    return result_df, errors


def get_rows_with_search_data(booking_search_df: pd.DataFrame) -> pd.DataFrame:
    """
    Filter TABLE 2 to return only rows that have search_data attached.
    
    Args:
        booking_search_df: DataFrame containing TABLE 2 (Booking_Search_Data)
    
    Returns:
        DataFrame containing only rows where search_data is not null
    """
    return booking_search_df[booking_search_df['search_data'].notna()].copy()

