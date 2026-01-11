"""
Expander module for transforming TABLE 2 into TABLE 3.
Expands each booking row into N rows based on the price[] array in search_data.
"""
import pandas as pd
import json
from typing import Tuple, List, Dict, Any


# Columns to extract from each price entry (as per PRD)
# These are the raw column names from the price object in search_data JSON
PRICE_COLUMNS_SOURCE = [
    'provider',
    'partner', 
    'base_fare',
    'total_tax',
    'display_price',
    'fare_sub_type',
    'fare_product',
    'onward_partner',
    'return_partner',
    'flightid',
    'priceid',
    'solutionId'
]

# Prefix for price columns to avoid conflicts with booking columns
PRICE_PREFIX = 'price_'


def expand_price_rows(booking_search_df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """
    Transform TABLE 2 (Booking_Search_Data) into TABLE 3 (MSE_PreJarvis_Booking).
    
    For each row:
    1. Read the 'onward_flight_no' column value
    2. Parse the 'search_data' JSON and look up the flight key
    3. The flight key maps to an ARRAY of flight objects
    4. Extract the 'price[]' array from each flight object
    5. Create N new rows (N = total price entries) with:
       - All original booking columns preserved
       - 12 price-level columns appended (prefixed with 'price_' to avoid conflicts)
       - A 'price_missing_fields' column flagging any missing fields
    
    Args:
        booking_search_df: DataFrame containing TABLE 2 with 'search_data' column
    
    Returns:
        Tuple of (DataFrame, List of error messages)
        - DataFrame is TABLE 3 (MSE_PreJarvis_Booking) with expanded rows
        - Error list contains transformation issues per row
    """
    errors = []
    expanded_rows = []
    
    # Get original columns (excluding 'search_data' which we'll drop in final output)
    original_columns = [col for col in booking_search_df.columns if col != 'search_data']
    
    # Create target column names with prefix to avoid duplicates
    price_columns_target = [f"{PRICE_PREFIX}{col}" for col in PRICE_COLUMNS_SOURCE]
    
    for idx, row in booking_search_df.iterrows():
        # Skip rows without search_data
        if pd.isna(row.get('search_data')):
            continue
        
        # Get the flight number to look up in JSON
        onward_flight_no = row.get('onward_flight_no')
        if pd.isna(onward_flight_no) or onward_flight_no == '':
            errors.append(f"Row {idx}: Missing 'onward_flight_no' - skipping transformation")
            continue
        
        # Parse the search_data JSON
        try:
            search_data = json.loads(row['search_data'])
        except json.JSONDecodeError as e:
            errors.append(f"Row {idx}: Invalid JSON in search_data - {str(e)}")
            continue
        
        # Look up the flight in search_data using exact key match
        flight_key = str(onward_flight_no).strip()
        flight_data = search_data.get(flight_key)
        
        if flight_data is None:
            # Try to find a partial match
            available_keys = list(search_data.keys())[:5]
            errors.append(f"Row {idx}: Flight key '{flight_key}' not found in search_data. "
                         f"Available keys: {available_keys}...")
            continue
        
        # Handle the case where flight_data is a LIST of flight objects
        # (each flight object has its own price array)
        if isinstance(flight_data, list):
            flight_objects = flight_data
        elif isinstance(flight_data, dict):
            # Single flight object (wrap in list for uniform processing)
            flight_objects = [flight_data]
        else:
            errors.append(f"Row {idx}: Unexpected data type for flight '{flight_key}': {type(flight_data)}")
            continue
        
        # Process each flight object
        prices_found = False
        for flight_obj in flight_objects:
            if not isinstance(flight_obj, dict):
                continue
            
            # Extract the price array from this flight object
            price_array = flight_obj.get('price', [])
            
            if not price_array:
                continue
            
            if not isinstance(price_array, list):
                errors.append(f"Row {idx}: 'price' is not an array for flight '{flight_key}'")
                continue
            
            prices_found = True
            
            # Create N rows for this booking (N = length of price array)
            for price_idx, price_entry in enumerate(price_array):
                if not isinstance(price_entry, dict):
                    continue
                
                # Start with all original booking columns
                new_row = {col: row[col] for col in original_columns}
                
                # Track missing fields for this price entry
                missing_fields = []
                
                # Append price-level columns with prefix to avoid conflicts
                for source_col, target_col in zip(PRICE_COLUMNS_SOURCE, price_columns_target):
                    value = price_entry.get(source_col)
                    new_row[target_col] = value
                    
                    # Track if field is missing
                    if value is None:
                        missing_fields.append(source_col)
                
                # Add a column to flag missing fields
                if missing_fields:
                    new_row['price_missing_fields'] = ', '.join(missing_fields)
                else:
                    new_row['price_missing_fields'] = None
                
                expanded_rows.append(new_row)
        
        if not prices_found:
            errors.append(f"Row {idx}: No 'price' arrays found in any flight objects for '{flight_key}'")
    
    # Create the final DataFrame (TABLE 3)
    if expanded_rows:
        result_df = pd.DataFrame(expanded_rows)
        # Ensure column order: original columns first, then price columns, then missing_fields flag
        final_columns = original_columns + price_columns_target + ['price_missing_fields']
        # Only include columns that exist
        final_columns = [col for col in final_columns if col in result_df.columns]
        result_df = result_df[final_columns]
    else:
        # Return empty DataFrame with expected columns
        result_df = pd.DataFrame(columns=original_columns + price_columns_target + ['price_missing_fields'])
        errors.append("No rows were expanded. Check that search_data contains valid flight keys and price arrays.")
    
    return result_df, errors


def get_transformation_summary(
    table2_df: pd.DataFrame, 
    table3_df: pd.DataFrame
) -> Dict[str, Any]:
    """
    Generate a summary of the transformation from TABLE 2 to TABLE 3.
    
    Returns:
        Dictionary with transformation statistics
    """
    rows_with_search_data = table2_df['search_data'].notna().sum() if 'search_data' in table2_df.columns else 0
    
    # Count rows with missing fields
    missing_field_count = 0
    if 'price_missing_fields' in table3_df.columns:
        missing_field_count = table3_df['price_missing_fields'].notna().sum()
    
    return {
        'table2_total_rows': len(table2_df),
        'table2_rows_with_search_data': rows_with_search_data,
        'table3_total_rows': len(table3_df),
        'expansion_factor': len(table3_df) / rows_with_search_data if rows_with_search_data > 0 else 0,
        'rows_with_missing_fields': int(missing_field_count)
    }
