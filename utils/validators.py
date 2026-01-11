"""
Validators module for data validation and error logging.
Provides validation functions for JSON structure and booking data.
"""
import json
from typing import Dict, List, Any, Tuple


def validate_json_structure(json_obj: Any) -> Tuple[bool, List[str]]:
    """
    Validate that a JSON object has the expected structure for search_data.
    
    Expected structure:
    {
        "flight_key": {
            "origin": "...",
            "destination": "...",
            "price": [
                {
                    "provider": "...",
                    "partner": "...",
                    "base_fare": ...,
                    ...
                }
            ]
        }
    }
    
    Args:
        json_obj: Parsed JSON object to validate
    
    Returns:
        Tuple of (is_valid, list of error messages)
    """
    errors = []
    
    if not isinstance(json_obj, dict):
        errors.append("JSON root must be an object/dictionary")
        return False, errors
    
    if not json_obj:
        errors.append("JSON object is empty")
        return False, errors
    
    # Check that at least one flight key exists with a price array
    has_valid_flight = False
    
    for flight_key, flight_data in json_obj.items():
        if not isinstance(flight_data, dict):
            errors.append(f"Flight '{flight_key}': value must be an object")
            continue
        
        if 'price' not in flight_data:
            errors.append(f"Flight '{flight_key}': missing 'price' array")
            continue
        
        price_array = flight_data['price']
        if not isinstance(price_array, list):
            errors.append(f"Flight '{flight_key}': 'price' must be an array")
            continue
        
        if not price_array:
            errors.append(f"Flight '{flight_key}': 'price' array is empty")
            continue
        
        has_valid_flight = True
    
    return has_valid_flight, errors


def validate_booking_data(df) -> Tuple[bool, List[str]]:
    """
    Validate that a DataFrame has the minimum required structure for booking data.
    
    Args:
        df: pandas DataFrame to validate
    
    Returns:
        Tuple of (is_valid, list of warning/error messages)
    """
    errors = []
    
    if df is None or df.empty:
        errors.append("DataFrame is empty or None")
        return False, errors
    
    # Check for critical column
    if 'onward_flight_no' not in df.columns:
        errors.append("Missing required column: 'onward_flight_no'. "
                     "This column is needed for matching flights in search_data.")
        return False, errors
    
    # Check for null values in critical column
    null_count = df['onward_flight_no'].isna().sum()
    if null_count > 0:
        errors.append(f"Warning: {null_count} rows have null 'onward_flight_no' values. "
                     "These rows will be skipped during transformation.")
    
    return True, errors


def parse_json_file(file_content: bytes) -> Tuple[Any, List[str]]:
    """
    Parse JSON from file bytes with error handling.
    
    Args:
        file_content: Raw bytes from uploaded JSON file
    
    Returns:
        Tuple of (parsed JSON object or None, list of error messages)
    """
    errors = []
    
    try:
        # Decode bytes to string
        content_str = file_content.decode('utf-8')
        
        # Parse JSON
        json_obj = json.loads(content_str)
        
        return json_obj, errors
        
    except UnicodeDecodeError as e:
        errors.append(f"File encoding error: {str(e)}. Please ensure the file is UTF-8 encoded.")
        return None, errors
    except json.JSONDecodeError as e:
        errors.append(f"Invalid JSON format: {str(e)}")
        return None, errors
    except Exception as e:
        errors.append(f"Unexpected error parsing JSON: {str(e)}")
        return None, errors

