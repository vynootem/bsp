# app/main.py - Main Streamlit Application
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import os

# Import local modules
from db_config import DatabaseManager
from auth import AuthManager
from utils import categorize_procurement, format_currency, generate_summary_stats, get_top_categories, get_top_vendors

# Add this after existing imports
from pr_detail_view import show_pr_detail
from ml_analyzer import ProcurementAnalyzer



# Page configuration
st.set_page_config(
    page_title="Bhilai Steel Plant - Procurement Analytics",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize database and auth
db = DatabaseManager()
auth = AuthManager()

# Create tables if they don't exist
db.create_tables_if_not_exist()
auth.create_default_admin()

# Custom CSS
st.markdown("""
<style>
    .main-header { font-size: 2rem; font-weight: bold; color: #1f3a93; text-align: center; margin-bottom: 1rem; }
    .metric-card { background-color: #f0f2f6; padding: 1rem; border-radius: 0.5rem; text-align: center; }
    .metric-value { font-size: 1.8rem; font-weight: bold; color: #1f3a93; }
    .metric-label { font-size: 0.8rem; color: #666; }
</style>
""", unsafe_allow_html=True)

# Session state initialization
if 'data' not in st.session_state:
    st.session_state.data = None
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False

# Authentication check
if not auth.require_auth():
    st.stop()

# Sidebar - Logout button
if st.sidebar.button("🚪 Logout"):
    auth.logout()

st.sidebar.markdown(f"**Logged in as:** {st.session_state.get('username', 'Unknown')}")

# Main header
st.markdown('<div class="main-header">🏭 Bhilai Steel Plant - Procurement Analytics</div>', unsafe_allow_html=True)

# File uploader
uploaded_file = st.sidebar.file_uploader(
    "📂 Upload Procurement Data (Excel)",
    type=['xlsx', 'xls'],
    help="Upload the procurement_data.xlsx file"
)

def load_and_process_data(file):
    """Load and process the uploaded Excel file"""
    try:
        df = pd.read_excel(file, sheet_name=0)
        
        # Convert date columns
        date_cols = ['PR_RELEASE_DATE', 'PO_RELEASE_DATE', 'PO_CREATE_DATE']
        for col in date_cols:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce')
        
        # Convert numeric columns
        if 'PR_VALUE' in df.columns:
            df['PR_VALUE'] = pd.to_numeric(df['PR_VALUE'], errors='coerce')
        if 'PO_VALUE' in df.columns:
            df['PO_VALUE'] = pd.to_numeric(df['PO_VALUE'], errors='coerce')
        
        # Extract year
        if 'PR_RELEASE_DATE' in df.columns:
            df['PR_YEAR'] = df['PR_RELEASE_DATE'].dt.year
        
        # Calculate savings
        if 'PR_VALUE' in df.columns and 'PO_VALUE' in df.columns:
            df['SAVINGS'] = df['PR_VALUE'].fillna(0) - df['PO_VALUE'].fillna(0)
            df['SAVINGS_PERCENT'] = (df['SAVINGS'] / df['PR_VALUE'].replace(0, pd.NA) * 100).fillna(0)
        
        # Calculate processing days
        if 'PR_RELEASE_DATE' in df.columns and 'PO_RELEASE_DATE' in df.columns:
            df['PROCESSING_DAYS'] = (df['PO_RELEASE_DATE'] - df['PR_RELEASE_DATE']).dt.days
        
        # Categorize
        df = categorize_procurement(df)
        
        return df
    except Exception as e:
        st.error(f"Error loading file: {str(e)}")
        return None

if uploaded_file:
    with st.spinner("Loading and processing data..."):
        df = load_and_process_data(uploaded_file)
        if df is not None:
            st.session_state.data = df
            # Save to database
            db.save_dataframe(df, 'procurement_data', if_exists='replace')
            st.sidebar.success(f"✅ Loaded {len(df)} records")
else:
    # Try to load from database
    if db.check_table_exists('procurement_data'):
        df = db.load_dataframe("SELECT * FROM procurement_data")
        if len(df) > 0:
            st.session_state.data = df
            st.sidebar.info(f"📊 Loaded {len(df)} records from database")




# Initialize ML analyzer
ml_analyzer = ProcurementAnalyzer()

# Navigation state
if 'page' not in st.session_state:
    st.session_state.page = "Dashboard"
if 'selected_pr' not in st.session_state:
    st.session_state.selected_pr = None
if 'show_tools' not in st.session_state:
    st.session_state.show_tools = False

# Top toolbar with tools and charts
st.markdown("---")
col1, col2, col3, col4, col5, col6 = st.columns([1, 1, 1, 1, 1, 4])

with col1:
    if st.button("📊 Dashboard", use_container_width=True):
        st.session_state.page = "Dashboard"
        st.session_state.selected_pr = None
        st.rerun()

with col2:
    if st.button("🔧 Tools", use_container_width=True):
        st.session_state.show_tools = not st.session_state.show_tools
        st.rerun()

with col3:
    if st.button("📈 Analytics", use_container_width=True):
        st.session_state.page = "Analytics"
        st.session_state.selected_pr = None
        st.rerun()

with col4:
    if st.button("📋 Reports", use_container_width=True):
        st.session_state.page = "Reports"
        st.rerun()

with col5:
    if st.button("ℹ️ Help", use_container_width=True):
        st.session_state.page = "Help"
        st.rerun()

st.markdown("---")

# Show tools panel if expanded
if st.session_state.show_tools:
    with st.expander("🔧 Tools & Utilities", expanded=True):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("**📊 Quick Analytics**")
            if st.button("View Top Vendors"):
                st.info("Top vendors will be displayed in dashboard")
            if st.button("Category Summary"):
                st.info("Category summary available in dashboard")
        
        with col2:
            st.markdown("**📁 Data Management**")
            if st.button("Export Full Data"):
                if st.session_state.data is not None:
                    csv = st.session_state.data.to_csv(index=False).encode('utf-8')
                    st.download_button("Download CSV", csv, "full_data.csv", "text/csv")
            if st.button("Data Quality Report"):
                st.info("Data quality report feature coming soon")
        
        with col3:
            st.markdown("**🤖 ML Features**")
            if st.button("Predict Delivery Risk"):
                st.info("Delivery risk prediction will be shown in Analytics tab")
            if st.button("Find Similar PRs"):
                st.info("Select a PR to find similar ones")

# Route to appropriate page
if st.session_state.selected_pr is not None and st.session_state.data is not None:
    # Show PR detail page
    show_pr_detail(st.session_state.data, st.session_state.selected_pr)
    
elif st.session_state.page == "Dashboard":
    # Your existing dashboard code here
    # (Keep all your existing dashboard code)
    pass

elif st.session_state.page == "Analytics":
    st.markdown("# 📈 Advanced Analytics")
    
    if st.session_state.data is not None:
        df = st.session_state.data
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 🎯 Delivery Risk Prediction")
            st.markdown("Predicts risk level for pending orders based on historical patterns")
            
            # Risk prediction
            risk_data = ml_analyzer.predict_delivery_risk(df)
            if risk_data:
                risk_df = pd.DataFrame(risk_data)
                st.dataframe(risk_df.head(10), use_container_width=True)
        
        with col2:
            st.markdown("### 📊 Category Performance")
            if 'CATEGORY' in df.columns and 'PO_VALUE' in df.columns:
                cat_stats = df.groupby('CATEGORY').agg({
                    'PO_VALUE': ['count', 'sum', 'mean'],
                    'SAVINGS_PERCENT': 'mean'
                }).round(2)
                cat_stats.columns = ['Count', 'Total Value', 'Avg Value', 'Avg Savings %']
                cat_stats = cat_stats.sort_values('Total Value', ascending=False)
                st.dataframe(cat_stats, use_container_width=True)
        
        st.markdown("### 🔮 Trend Forecasting")
        if 'PR_RELEASE_DATE' in df.columns and 'PO_VALUE' in df.columns:
            monthly = df.groupby(df['PR_RELEASE_DATE'].dt.to_period('M'))['PO_VALUE'].sum().reset_index()
            monthly['PR_RELEASE_DATE'] = monthly['PR_RELEASE_DATE'].astype(str)
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=monthly['PR_RELEASE_DATE'], y=monthly['PO_VALUE'],
                                    mode='lines+markers', name='Actual',
                                    line=dict(color='#1f3a93', width=2)))
            
            # Simple forecast (3-month moving average)
            if len(monthly) >= 3:
                forecast = monthly['PO_VALUE'].rolling(3).mean().iloc[-1]
                fig.add_hline(y=forecast, line_dash="dash", line_color="red",
                             annotation_text=f"3-Month Avg Forecast: ₹{forecast/1e6:.1f}M")
            
            fig.update_layout(title="Monthly Spend Trend with Forecast",
                            xaxis_title="Month", yaxis_title="Value (₹)",
                            height=400)
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Please upload data first to see analytics")

elif st.session_state.page == "Reports":
    st.markdown("# 📋 Reports")
    
    if st.session_state.data is not None:
        df = st.session_state.data
        
        report_type = st.selectbox("Select Report Type", 
                                   ["Category Summary", "Vendor Performance", "Monthly Trends", "Savings Analysis"])
        
        if report_type == "Category Summary":
            if 'CATEGORY' in df.columns:
                summary = df.groupby('CATEGORY').agg({
                    'PR_NUMBER': 'count',
                    'PO_VALUE': ['sum', 'mean', 'median']
                }).round(2)
                summary.columns = ['PR Count', 'Total Value', 'Average Value', 'Median Value']
                st.dataframe(summary, use_container_width=True)
                
                csv = summary.reset_index().to_csv(index=False).encode('utf-8')
                st.download_button("Download Report", csv, "category_summary.csv", "text/csv")
        
        elif report_type == "Vendor Performance":
            if 'L1_PARTY_NAME' in df.columns:
                vendor_summary = df.groupby('L1_PARTY_NAME').agg({
                    'PR_NUMBER': 'count',
                    'PO_VALUE': ['sum', 'mean'],
                    'SAVINGS_PERCENT': 'mean'
                }).round(2).head(20)
                vendor_summary.columns = ['PR Count', 'Total Value', 'Average Value', 'Avg Savings %']
                st.dataframe(vendor_summary, use_container_width=True)
                
                csv = vendor_summary.reset_index().to_csv(index=False).encode('utf-8')
                st.download_button("Download Report", csv, "vendor_performance.csv", "text/csv")
    else:
        st.info("Please upload data first to generate reports")

elif st.session_state.page == "Help":
    st.markdown("# ℹ️ Help & Documentation")
    
    with st.expander("📖 How to Use This Application"):
        st.markdown("""
        ### Getting Started
        1. **Upload your Excel file** using the sidebar uploader
        2. Data is automatically saved to MySQL database
        3. Use filters to analyze specific data
        4. Click on any PR number to view detailed analysis
        
        ### Features
        - **Dashboard**: Overview with key metrics and charts
        - **PR Detail View**: Click any PR for comprehensive analysis
        - **Analytics**: ML-powered insights and predictions
        - **Reports**: Generate and export various reports
        
        ### Filters Available
        - Year selection
        - Category filter
        - Vendor filter
        - Tender type
        - Value range
        - Date range
        - Text search
        
        ### Understanding the Metrics
        - **Savings**: Difference between estimated and actual cost
        - **Processing Days**: Time from PR creation to PO release
        - **Tender Types**: Open, Limited, Proprietary, Repeat Order
        """)
    
    with st.expander("🔧 Troubleshooting"):
        st.markdown("""
        ### Common Issues
        
        **No data showing?**
        - Ensure your Excel has columns like PR_NUMBER, PR_DESC, PO_VALUE
        - Check that dates are in proper format
        
        **Login issues?**
        - Default credentials: admin / admin123
        - Check MySQL connection in secrets.toml
        
        **Slow performance?**
        - Use filters to reduce data volume
        - Large files may take time to load initially
        """)
    
    with st.expander("📧 Support"):
        st.markdown("""
        For technical support:
        - Check the logs in `logs/app.log`
        - Verify MySQL connection settings
        - Ensure all Python packages are installed
        """)

# Your existing dashboard code continues here...
# (Keep all your existing charts, filters, and data display code)



# Display dashboard if data exists
if st.session_state.data is not None:
    df = st.session_state.data
    
    # Filters
    st.sidebar.markdown("## 🔍 Filters")
    
    # Year filter
    if 'PR_YEAR' in df.columns:
        years = ['All'] + sorted(df['PR_YEAR'].dropna().unique().tolist())
        selected_year = st.sidebar.selectbox("Year", years)
        if selected_year != 'All':
            df = df[df['PR_YEAR'] == selected_year]
    
    # Category filter
    if 'CATEGORY' in df.columns:
        categories = ['All'] + sorted(df['CATEGORY'].dropna().unique().tolist())
        selected_category = st.sidebar.selectbox("Category", categories)
        if selected_category != 'All':
            df = df[df['CATEGORY'] == selected_category]
    
    # KPI Cards
    stats = generate_summary_stats(df)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{stats['total_prs']:,}</div>
            <div class="metric-label">Total PRs</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{format_currency(stats['total_value'])}</div>
            <div class="metric-label">Total PO Value</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{stats['unique_vendors']:,}</div>
            <div class="metric-label">Unique Vendors</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{stats['savings_percent']:.1f}%</div>
            <div class="metric-label">Avg Savings</div>
        </div>
        """, unsafe_allow_html=True)
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Top Categories by Value")
        top_cats = get_top_categories(df)
        if len(top_cats) > 0:
            fig = px.bar(top_cats, x='CATEGORY', y='PO_VALUE', 
                        title="Spend by Category",
                        labels={'CATEGORY': 'Category', 'PO_VALUE': 'Value (₹)'},
                        color='PO_VALUE', color_continuous_scale='Blues')
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("🏢 Top Vendors by Value")
        top_vendors = get_top_vendors(df, 10)
        if len(top_vendors) > 0:
            fig = px.bar(top_vendors, x='L1_PARTY_NAME', y='PO_VALUE',
                        title="Top 10 Vendors",
                        labels={'L1_PARTY_NAME': 'Vendor', 'PO_VALUE': 'Value (₹)'},
                        color='PO_VALUE', color_continuous_scale='Greens')
            fig.update_layout(height=400, xaxis_tickangle=45)
            st.plotly_chart(fig, use_container_width=True)
    
    # Monthly trend
    if 'PR_RELEASE_DATE' in df.columns:
        st.subheader("📈 Monthly Procurement Trend")
        monthly = df.groupby(df['PR_RELEASE_DATE'].dt.to_period('M')).agg({
            'PO_VALUE': 'sum',
            'PR_NUMBER': 'count'
        }).reset_index()
        monthly['PR_RELEASE_DATE'] = monthly['PR_RELEASE_DATE'].astype(str)
        
        fig = go.Figure()
        fig.add_trace(go.Bar(x=monthly['PR_RELEASE_DATE'], y=monthly['PR_NUMBER'], 
                            name="Number of PRs", marker_color='#1f3a93'))
        fig.add_trace(go.Scatter(x=monthly['PR_RELEASE_DATE'], y=monthly['PO_VALUE']/1e6,
                                name="Value (₹M)", marker_color='#e74c3c', line=dict(width=3)))
        fig.update_layout(title="Monthly PR Count and Value", height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Category pie chart
    if 'CATEGORY' in df.columns and 'PO_VALUE' in df.columns:
        st.subheader("🥧 Spend Distribution by Category")
        category_data = df.groupby('CATEGORY')['PO_VALUE'].sum()
        fig = px.pie(values=category_data.values, names=category_data.index, 
                    title="Procurement by Category",
                    color_discrete_sequence=px.colors.qualitative.Set3)
        fig.update_layout(height=450)
        st.plotly_chart(fig, use_container_width=True)
    
    # Data table
    st.subheader("📋 Procurement Data")
    
    # Prepare display columns
    display_cols = ['PR_NUMBER', 'PR_DESC', 'L1_PARTY_NAME', 'PO_VALUE', 'CATEGORY']
    available_cols = [col for col in display_cols if col in df.columns]
    
    if available_cols:
        display_df = df[available_cols].copy()
        if 'PO_VALUE' in display_df.columns:
            display_df['PO_VALUE'] = display_df['PO_VALUE'].apply(lambda x: format_currency(x) if pd.notna(x) else "")
        st.dataframe(display_df.head(100), use_container_width=True)
        st.caption(f"Showing first 100 of {len(df)} records")
    
    # Download button
    csv = df.to_csv(index=False).encode('utf-8')
    st.download_button("📥 Download Data as CSV", csv, "procurement_data.csv", "text/csv")

else:
    st.info("👈 Please upload a procurement Excel file to get started")
    
    # Show instructions
    with st.expander("📖 How to Use"):
        st.markdown("""
        1. **Upload your Excel file** using the sidebar uploader
        2. Wait for the data to load and process
        3. Use filters to narrow down data
        4. View charts and metrics automatically
        5. Download filtered data as CSV
        
        **Expected columns in Excel:**
        - PR_NUMBER, PO_NUMBER, PR_DESC
        - PR_VALUE, PO_VALUE
        - PR_RELEASE_DATE, PO_RELEASE_DATE
        - VENDOR_CODE, L1_PARTY_NAME
        """)