"""
MSE Data Analysis Application
Multi-Supplier Engine: Search Data Analysis

This Streamlit application processes flight booking data through three transformation stages:
1. TABLE 1: Booking_Data - Uploaded from CSV/Excel
2. TABLE 2: Booking_Search_Data - TABLE 1 with linked search_data JSON (1 JSON per row)
3. TABLE 3: MSE_PreJarvis_Booking - Expanded rows based on price[] arrays
"""
import streamlit as st
import pandas as pd
import json
import time
from io import BytesIO

# Import transformation modules
from transformations.parser import parse_booking_file
from transformations.linker import link_search_data, get_rows_with_search_data
from transformations.expander import expand_price_rows, get_transformation_summary

# Import utility modules
from utils.validators import validate_json_structure, parse_json_file, validate_booking_data


# =============================================================================
# PAGE CONFIGURATION
# =============================================================================
st.set_page_config(
    page_title="MSE Data Analysis",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# =============================================================================
# CUSTOM CSS FOR PROFESSIONAL UI
# =============================================================================
st.markdown("""
<style>
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Main container styling */
    .main-header {
        font-size: 2rem;
        font-weight: 700;
        color: #1a1a2e;
        margin-bottom: 0.5rem;
    }
    
    .sub-header {
        font-size: 1rem;
        color: #6b7280;
        margin-bottom: 2rem;
    }
    
    /* Step indicator styling */
    .step-container {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: #f8fafc;
        padding: 1rem 1.5rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        border: 1px solid #e2e8f0;
    }
    
    .step-item {
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    .step-number {
        width: 28px;
        height: 28px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.875rem;
        font-weight: 600;
    }
    
    .step-active {
        background: #6366f1;
        color: white;
    }
    
    .step-completed {
        background: #10b981;
        color: white;
    }
    
    .step-pending {
        background: #e2e8f0;
        color: #64748b;
    }
    
    .step-text {
        font-size: 0.875rem;
        color: #374151;
    }
    
    .step-divider {
        flex-grow: 1;
        height: 2px;
        background: #e2e8f0;
        margin: 0 1rem;
    }
    
    /* Card styling */
    .data-card {
        background: white;
        border-radius: 12px;
        padding: 1.5rem;
        border: 1px solid #e2e8f0;
        margin-bottom: 1rem;
    }
    
    .card-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 1rem;
    }
    
    .card-title {
        font-size: 1.125rem;
        font-weight: 600;
        color: #1a1a2e;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    .card-subtitle {
        font-size: 0.875rem;
        color: #6b7280;
    }
    
    /* Upload button styling */
    .upload-btn {
        background: transparent;
        border: 1px solid #6366f1;
        color: #6366f1;
        padding: 0.375rem 0.75rem;
        border-radius: 6px;
        font-size: 0.75rem;
        font-weight: 500;
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        gap: 0.25rem;
    }
    
    .upload-btn:hover {
        background: #6366f1;
        color: white;
    }
    
    .uploaded-badge {
        background: #dcfce7;
        color: #166534;
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 500;
    }
    
    /* Primary CTA button */
    .stButton > button[kind="primary"] {
        background: #6366f1;
        color: white;
        border: none;
        padding: 0.75rem 1.5rem;
        border-radius: 8px;
        font-weight: 600;
        font-size: 0.875rem;
    }
    
    .stButton > button[kind="primary"]:hover {
        background: #4f46e5;
    }
    
    .stButton > button[kind="primary"]:disabled {
        background: #cbd5e1;
        cursor: not-allowed;
    }
    
    /* Progress indicator */
    .progress-container {
        background: #f0f9ff;
        border: 1px solid #bae6fd;
        border-radius: 8px;
        padding: 1rem;
        margin: 1rem 0;
    }
    
    .progress-text {
        color: #0369a1;
        font-size: 0.875rem;
        font-weight: 500;
    }
    
    /* Version badge */
    .version-badge {
        background: #f1f5f9;
        color: #6366f1;
        padding: 0.375rem 0.75rem;
        border-radius: 6px;
        font-size: 0.75rem;
        font-weight: 500;
        display: inline-flex;
        align-items: center;
        gap: 0.375rem;
    }
    
    /* Table styling */
    .dataframe {
        font-size: 0.875rem !important;
    }
    
    /* Instruction box */
    .instruction-box {
        background: #fef3c7;
        border: 1px solid #fcd34d;
        border-radius: 8px;
        padding: 1rem;
        margin: 1rem 0;
    }
    
    .instruction-text {
        color: #92400e;
        font-size: 0.875rem;
    }
    
    /* Success box */
    .success-box {
        background: #dcfce7;
        border: 1px solid #86efac;
        border-radius: 8px;
        padding: 1rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)


# =============================================================================
# SESSION STATE INITIALIZATION
# =============================================================================
def init_session_state():
    """Initialize all session state variables."""
    if 'booking_data' not in st.session_state:
        st.session_state.booking_data = None  # TABLE 1: Booking_Data
    
    if 'search_data_map' not in st.session_state:
        st.session_state.search_data_map = {}  # Dict[row_idx, json_obj] - ONE JSON per row
    
    if 'booking_search_data' not in st.session_state:
        st.session_state.booking_search_data = None  # TABLE 2: Booking_Search_Data
    
    if 'mse_prejarvis_booking' not in st.session_state:
        st.session_state.mse_prejarvis_booking = None  # TABLE 3: MSE_PreJarvis_Booking
    
    if 'current_step' not in st.session_state:
        st.session_state.current_step = 1  # Steps: 1=Upload CSV, 2=Map Search Data, 3=Review, 4=Export
    
    if 'is_processing' not in st.session_state:
        st.session_state.is_processing = False
    
    if 'errors' not in st.session_state:
        st.session_state.errors = []


# =============================================================================
# STEP INDICATOR COMPONENT
# =============================================================================
def render_step_indicator():
    """Render the step progress indicator at the top."""
    current = st.session_state.current_step
    
    steps = [
        (1, "Upload CSV", "📁"),
        (2, "Map Search Data", "🔗"),
        (3, "Review Data", "👁️"),
        (4, "Final Output", "📥")
    ]
    
    cols = st.columns([1, 0.3, 1, 0.3, 1, 0.3, 1, 1])
    
    for i, (step_num, step_name, icon) in enumerate(steps):
        col_idx = i * 2
        with cols[col_idx]:
            if step_num < current:
                status = "✅"
                color = "#10b981"
            elif step_num == current:
                status = str(step_num)
                color = "#6366f1"
            else:
                status = str(step_num)
                color = "#94a3b8"
            
            st.markdown(f"""
                <div style="display: flex; align-items: center; gap: 8px;">
                    <div style="width: 28px; height: 28px; border-radius: 50%; 
                                background: {color if step_num <= current else '#e2e8f0'}; 
                                color: {'white' if step_num <= current else '#64748b'};
                                display: flex; align-items: center; justify-content: center;
                                font-size: 0.75rem; font-weight: 600;">
                        {status}
                    </div>
                    <span style="font-size: 0.875rem; color: {'#374151' if step_num <= current else '#94a3b8'};">
                        {step_name}
                    </span>
                </div>
            """, unsafe_allow_html=True)
        
        # Divider between steps
        if i < len(steps) - 1:
            with cols[col_idx + 1]:
                st.markdown("""
                    <div style="height: 2px; background: #e2e8f0; margin-top: 14px;"></div>
                """, unsafe_allow_html=True)
    
    # Version badge on the right
    with cols[-1]:
        st.markdown("""
            <div style="text-align: right;">
                <span style="background: #f1f5f9; color: #6366f1; padding: 6px 12px; 
                            border-radius: 6px; font-size: 0.75rem; font-weight: 500;">
                    📋 Supplier Engine v2.5
                </span>
            </div>
        """, unsafe_allow_html=True)


# =============================================================================
# STEP 1: UPLOAD CSV
# =============================================================================
def render_step1_upload():
    """Render Step 1: Upload booking data CSV/Excel."""
    st.markdown("### 📁 Upload Booking Data")
    st.markdown("Upload your booking data file (CSV or Excel) to get started.")
    
    # Instruction
    st.info("📌 **Next Step:** Upload your CSV/Excel file containing booking records. The file should include columns like `booking_date`, `customer_id`, `order_id`, `onward_flight_no`, etc.")
    
    uploaded_file = st.file_uploader(
        "Choose a CSV or Excel file",
        type=['csv', 'xlsx', 'xls'],
        key='booking_file_uploader',
        label_visibility="collapsed"
    )
    
    if uploaded_file is not None:
        # Show processing indicator
        with st.spinner(""):
            progress_placeholder = st.empty()
            progress_placeholder.markdown("""
                <div class="progress-container">
                    <div class="progress-text">⏳ Processing file... Please wait</div>
                </div>
            """, unsafe_allow_html=True)
            
            start_time = time.time()
            df, errors = parse_booking_file(uploaded_file)
            elapsed = time.time() - start_time
            
            progress_placeholder.empty()
        
        if errors:
            for error in errors:
                if error.startswith("Warning"):
                    st.warning(error)
                else:
                    st.error(error)
        
        if not df.empty:
            st.session_state.booking_data = df
            st.session_state.current_step = 2
            st.success(f"✅ Successfully loaded **{len(df)} rows** with **{len(df.columns)} columns** in {elapsed:.2f}s")
            
            # Show preview
            st.markdown("#### Preview")
            st.dataframe(df.head(5), use_container_width=True)
            
            # CTA to proceed
            st.markdown("---")
            if st.button("➡️ Proceed to Map Search Data", type="primary", use_container_width=True):
                st.rerun()


# =============================================================================
# STEP 2: MAP SEARCH DATA
# =============================================================================
def render_step2_map_search_data():
    """Render Step 2: Map search data JSON to each booking row."""
    if st.session_state.booking_data is None:
        st.warning("Please upload booking data first.")
        if st.button("← Go to Upload"):
            st.session_state.current_step = 1
            st.rerun()
        return
    
    df = st.session_state.booking_data
    
    # Header with CTA
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown("### 🗂️ Table 1: Booking Data")
        st.markdown("Mapping Search Data JSON to Booking Rows")
    
    with col2:
        # Count rows with search data
        uploaded_count = len(st.session_state.search_data_map)
        total_count = len(df)
        
        # CTA button - disabled during processing or if no uploads
        cta_disabled = st.session_state.is_processing or uploaded_count == 0
        
        if st.button(
            f"SUBMIT & VIEW DATA →", 
            type="primary", 
            disabled=cta_disabled,
            use_container_width=True,
            key="submit_cta"
        ):
            st.session_state.is_processing = True
            st.rerun()
    
    # Progress indicator during processing
    if st.session_state.is_processing:
        progress_placeholder = st.empty()
        progress_placeholder.markdown("""
            <div class="progress-container">
                <div class="progress-text">⏳ Processing and linking search data... Please wait</div>
            </div>
        """, unsafe_allow_html=True)
        
        start_time = time.time()
        result_df, errors = link_search_data(
            st.session_state.booking_data,
            st.session_state.search_data_map
        )
        elapsed = time.time() - start_time
        
        progress_placeholder.empty()
        st.session_state.is_processing = False
        
        if errors:
            for error in errors:
                st.error(error)
        
        if not result_df.empty:
            st.session_state.booking_search_data = result_df
            st.session_state.current_step = 3
            st.success(f"✅ Created TABLE 2 with {len(st.session_state.search_data_map)} linked rows in {elapsed:.2f}s")
            time.sleep(1)
            st.rerun()
        return
    
    # Status bar
    st.markdown(f"""
        <div style="background: #f0f9ff; border: 1px solid #bae6fd; border-radius: 8px; 
                    padding: 0.75rem 1rem; margin: 1rem 0; display: flex; justify-content: space-between;">
            <span style="color: #0369a1; font-size: 0.875rem;">
                📊 <strong>{uploaded_count}</strong> of <strong>{total_count}</strong> rows have search data uploaded
            </span>
            <span style="color: #0369a1; font-size: 0.875rem;">
                {'✅ Ready to submit' if uploaded_count > 0 else '⚠️ Upload at least one JSON to proceed'}
            </span>
        </div>
    """, unsafe_allow_html=True)
    
    # Instruction
    if uploaded_count == 0:
        st.warning("📌 **Action Required:** Click 'Upload JSON' for each row to attach search data. Each booking row can have exactly ONE search data JSON file.")
    else:
        st.info(f"📌 **Next Step:** Click 'SUBMIT & VIEW DATA' to create TABLE 2 and proceed to review.")
    
    # Display columns for the table
    display_cols = ['booking_date', 'customer_id', 'order_id', 'name', 'onward_flight_no']
    display_cols = [c for c in display_cols if c in df.columns]
    if not display_cols:
        display_cols = df.columns[:5].tolist()
    
    # Create table with upload buttons
    st.markdown("---")
    
    # Table header
    header_cols = st.columns([1, 1.5, 1.5, 2, 1.2, 1.5])
    headers = ['Booking Date', 'Customer ID', 'Order ID', 'Name', 'Onward Flight', 'Search Data']
    for col, header in zip(header_cols, headers):
        col.markdown(f"**{header}**")
    
    st.markdown("<hr style='margin: 0.5rem 0; border-color: #e2e8f0;'>", unsafe_allow_html=True)
    
    # Table rows with upload buttons
    for idx in range(min(len(df), 50)):  # Limit to 50 rows for performance
        row = df.iloc[idx]
        row_cols = st.columns([1, 1.5, 1.5, 2, 1.2, 1.5])
        
        # Display data columns
        col_mapping = {
            0: 'booking_date',
            1: 'customer_id', 
            2: 'order_id',
            3: 'name',
            4: 'onward_flight_no'
        }
        
        for i in range(5):
            col_name = col_mapping.get(i)
            if col_name and col_name in df.columns:
                value = row.get(col_name, '')
                # Truncate long values
                display_val = str(value)[:20] + '...' if len(str(value)) > 20 else str(value)
                row_cols[i].markdown(f"<span style='font-size: 0.875rem;'>{display_val}</span>", unsafe_allow_html=True)
            else:
                row_cols[i].markdown("-")
        
        # Upload button / status column
        with row_cols[5]:
            if idx in st.session_state.search_data_map:
                # Already uploaded - show status and option to re-upload
                col_a, col_b = st.columns([2, 1])
                with col_a:
                    st.markdown("""
                        <span style="background: #dcfce7; color: #166534; padding: 4px 8px; 
                                    border-radius: 4px; font-size: 0.75rem; font-weight: 500;">
                            ✅ Uploaded
                        </span>
                    """, unsafe_allow_html=True)
                with col_b:
                    if st.button("🔄", key=f"reupload_{idx}", help="Re-upload JSON"):
                        del st.session_state.search_data_map[idx]
                        st.rerun()
            else:
                # Upload button
                json_file = st.file_uploader(
                    "Upload",
                    type=['json'],
                    key=f'json_row_{idx}',
                    label_visibility="collapsed"
                )
                
                if json_file is not None:
                    json_obj, errors = parse_json_file(json_file.read())
                    
                    if errors:
                        for error in errors:
                            st.error(f"Row {idx}: {error}")
                    elif json_obj:
                        # Validate and store
                        is_valid, val_errors = validate_json_structure(json_obj)
                        if val_errors:
                            for error in val_errors:
                                st.warning(f"Row {idx}: {error}")
                        
                        # Store the JSON (overwrite if exists - only ONE per row)
                        st.session_state.search_data_map[idx] = json_obj
                        st.rerun()
    
    # Show more rows indicator
    if len(df) > 50:
        st.info(f"Showing first 50 rows. Total rows: {len(df)}")


# =============================================================================
# STEP 3: REVIEW DATA
# =============================================================================
def render_step3_review():
    """Render Step 3: Review linked data and transform."""
    if st.session_state.booking_search_data is None:
        st.warning("Please complete the search data mapping first.")
        if st.button("← Go to Map Search Data"):
            st.session_state.current_step = 2
            st.rerun()
        return
    
    df = st.session_state.booking_search_data
    rows_with_data = get_rows_with_search_data(df)
    
    # Header with CTA
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown("### 👁️ Table 2: Booking Search Data")
        st.markdown("Review the linked data before transformation")
    
    with col2:
        cta_disabled = st.session_state.is_processing or len(rows_with_data) == 0
        
        if st.button(
            "TRANSFORM DATA →",
            type="primary",
            disabled=cta_disabled,
            use_container_width=True,
            key="transform_cta"
        ):
            st.session_state.is_processing = True
            st.rerun()
    
    # Progress indicator during processing
    if st.session_state.is_processing:
        progress_placeholder = st.empty()
        progress_placeholder.markdown("""
            <div class="progress-container">
                <div class="progress-text">⏳ Transforming data... Expanding price arrays into rows. Please wait</div>
            </div>
        """, unsafe_allow_html=True)
        
        # Add progress bar
        progress_bar = st.progress(0)
        
        start_time = time.time()
        
        # Simulate progress updates
        for i in range(20):
            time.sleep(0.05)
            progress_bar.progress((i + 1) * 5)
        
        result_df, errors = expand_price_rows(rows_with_data)
        elapsed = time.time() - start_time
        
        progress_bar.progress(100)
        progress_placeholder.empty()
        progress_bar.empty()
        st.session_state.is_processing = False
        
        if errors:
            st.subheader("⚠️ Transformation Warnings")
            for error in errors:
                st.warning(error)
        
        if not result_df.empty:
            st.session_state.mse_prejarvis_booking = result_df
            st.session_state.current_step = 4
            
            summary = get_transformation_summary(rows_with_data, result_df)
            st.success(f"""
                ✅ Transformation complete in {elapsed:.2f}s
                - Input rows: {summary['table2_rows_with_search_data']}
                - Output rows: {summary['table3_total_rows']}  
                - Expansion factor: {summary['expansion_factor']:.2f}x
            """)
            time.sleep(1.5)
            st.rerun()
        else:
            st.error("Transformation produced no results. Check the errors above.")
        return
    
    # Stats
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Rows", len(df))
    with col2:
        st.metric("Rows with Search Data", len(rows_with_data))
    with col3:
        st.metric("Ready for Transform", len(rows_with_data))
    
    # Instruction
    st.info("📌 **Next Step:** Review the data below. Click 'TRANSFORM DATA' to expand each row based on its price[] array and create TABLE 3.")
    
    # Preview
    st.markdown("#### Data Preview (excluding search_data JSON)")
    preview_cols = [c for c in rows_with_data.columns if c != 'search_data']
    st.dataframe(rows_with_data[preview_cols], use_container_width=True, height=400)
    
    # Sample search data preview
    with st.expander("🔍 Preview Search Data Structure (First Row)"):
        if len(rows_with_data) > 0:
            try:
                first_idx = rows_with_data.index[0]
                search_data = json.loads(rows_with_data.loc[first_idx, 'search_data'])
                st.json(search_data)
            except:
                st.error("Could not parse search data")


# =============================================================================
# STEP 4: FINAL OUTPUT
# =============================================================================
def render_step4_export():
    """Render Step 4: Export final results."""
    if st.session_state.mse_prejarvis_booking is None:
        st.warning("Please complete the data transformation first.")
        if st.button("← Go to Review"):
            st.session_state.current_step = 3
            st.rerun()
        return
    
    df = st.session_state.mse_prejarvis_booking
    
    st.markdown("### 📥 Table 3: MSE PreJarvis Booking")
    st.markdown("Final transformed data ready for download")
    
    # Check for rows with missing fields
    missing_fields_count = 0
    if 'price_missing_fields' in df.columns:
        missing_fields_count = df['price_missing_fields'].notna().sum()
    
    # Success message
    st.markdown("""
        <div class="success-box">
            <span style="color: #166534; font-size: 0.875rem;">
                ✅ <strong>Transformation Complete!</strong> Your data has been expanded based on price arrays. 
                Download the results below.
            </span>
        </div>
    """, unsafe_allow_html=True)
    
    # Warning for missing fields
    if missing_fields_count > 0:
        st.warning(f"⚠️ **{missing_fields_count} rows** have missing price fields. Check the 'price_missing_fields' column for details.")
    
    # Stats
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Total Rows", len(df))
    with col2:
        st.metric("Total Columns", len(df.columns))
    with col3:
        if 'order_id' in df.columns:
            st.metric("Unique Bookings", df['order_id'].nunique())
    with col4:
        if 'price_provider' in df.columns:
            st.metric("Unique Providers", df['price_provider'].nunique())
    with col5:
        st.metric("⚠️ Missing Fields", missing_fields_count)
    
    # Download buttons
    st.markdown("---")
    st.markdown("#### 📥 Download Options")
    
    col1, col2, col3 = st.columns([1, 1, 2])
    
    with col1:
        # CSV Download
        csv_buffer = BytesIO()
        df.to_csv(csv_buffer, index=False)
        csv_data = csv_buffer.getvalue()
        
        st.download_button(
            label="⬇️ Download CSV",
            data=csv_data,
            file_name="MSE_PreJarvis_Booking.csv",
            mime="text/csv",
            use_container_width=True
        )
    
    with col2:
        # Excel Download
        excel_buffer = BytesIO()
        with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='MSE_PreJarvis_Booking')
        excel_data = excel_buffer.getvalue()
        
        st.download_button(
            label="⬇️ Download Excel",
            data=excel_data,
            file_name="MSE_PreJarvis_Booking.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
    
    # Data preview
    st.markdown("---")
    st.markdown("#### 📋 Data Preview")
    
    # Style dataframe to highlight rows with missing fields
    if 'price_missing_fields' in df.columns and missing_fields_count > 0:
        def highlight_missing(row):
            if pd.notna(row.get('price_missing_fields')):
                return ['background-color: #fef3c7'] * len(row)  # Yellow highlight
            return [''] * len(row)
        
        styled_df = df.style.apply(highlight_missing, axis=1)
        st.dataframe(styled_df, use_container_width=True, height=400)
        st.caption("🟡 Yellow rows have missing price fields")
    else:
        st.dataframe(df, use_container_width=True, height=400)
    
    # Column info
    with st.expander("📊 Column Information"):
        col_info = pd.DataFrame({
            'Column': df.columns,
            'Type': df.dtypes.astype(str),
            'Non-Null': df.notna().sum().values
        })
        st.dataframe(col_info, use_container_width=True)
    
    # Show missing fields summary
    if 'price_missing_fields' in df.columns and missing_fields_count > 0:
        with st.expander("⚠️ Missing Fields Details"):
            missing_df = df[df['price_missing_fields'].notna()][['order_id', 'onward_flight_no', 'price_missing_fields']].head(50)
            st.dataframe(missing_df, use_container_width=True)
            st.caption("Showing up to 50 rows with missing fields")
    
    # Start over option
    st.markdown("---")
    if st.button("🔄 Start New Analysis", use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()


# =============================================================================
# MAIN APPLICATION
# =============================================================================
def main():
    """Main application entry point."""
    # Initialize session state
    init_session_state()
    
    # Header
    st.markdown('<h1 class="main-header">Multi-Supplier Engine: Search Data Analysis</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Data transformation pipeline for search and booking mapping.</p>', unsafe_allow_html=True)
    
    # Step indicator
    render_step_indicator()
    
    st.markdown("---")
    
    # Render current step
    current_step = st.session_state.current_step
    
    if current_step == 1:
        render_step1_upload()
    elif current_step == 2:
        render_step2_map_search_data()
    elif current_step == 3:
        render_step3_review()
    elif current_step == 4:
        render_step4_export()
    
    # Footer
    st.markdown("---")
    st.markdown(
        "<div style='text-align: center; color: #94a3b8; font-size: 0.75rem;'>"
        "MSE Data Analysis | Multi-Supplier Engine Search Data Analysis Tool"
        "</div>",
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
