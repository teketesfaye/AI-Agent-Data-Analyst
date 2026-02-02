import streamlit as st
import pandas as pd
import os
import json
import time
from datetime import datetime
from Pages.messages import HumanMessage, AIMessage, ToolMessage
from Pages.backend import PythonChatbot, InputData
import pickle
from Pages.graph.tools import load_any_dataset
import plotly.express as px
import plotly.graph_objects as go

# Bootstrap Colors
COLORS = {
    'primary': '#362ec4',
    'secondary': '#8f5325',
    'success': '#3e8d63',
    'info': '#7854e4',
    'warning': '#b8c924',
    'danger': '#d62518',
    'light': '#f8f9fa',
    'dark': '#343a40'
}

# Create necessary directories
for directory in ["uploads", "images/plotly_figures/pickle"]:
    if not os.path.exists(directory):
        os.makedirs(directory)

def local_css(file_name):
    with open(file_name) as f:
        st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

local_css("style.css")

# Custom CSS for enhanced UI components with Bootstrap colors
st.markdown(f"""
<style>
    /* Header Section */
    .main-header {{
        background: linear-gradient(135deg, {COLORS['primary']} 0%, {COLORS['info']} 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        box-shadow: 0 10px 40px rgba(54, 46, 196, 0.3);
    }}
    .main-header h1 {{
        color: white !important;
        -webkit-text-fill-color: white !important;
        font-size: 2.5rem;
        font-weight: 800;
        margin: 0;
    }}
    .main-header p {{
        color: rgba(255,255,255,0.9) !important;
        font-size: 1.1rem;
        margin-top: 0.5rem;
        margin-bottom: 0;
    }}

    /* KPI Card Styles */
    .kpi-card {{
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        border: 1px solid rgba(54, 46, 196, 0.1);
        transition: all 0.3s ease;
        height: 100%;
    }}
    .kpi-card:hover {{
        transform: translateY(-4px);
        box-shadow: 0 12px 40px rgba(54, 46, 196, 0.15);
    }}
    .kpi-icon {{
        width: 48px;
        height: 48px;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.5rem;
        margin-bottom: 1rem;
    }}
    .kpi-icon.primary {{ background: linear-gradient(135deg, {COLORS['primary']} 0%, {COLORS['info']} 100%); }}
    .kpi-icon.success {{ background: linear-gradient(135deg, {COLORS['success']} 0%, #4da876 100%); }}
    .kpi-icon.warning {{ background: linear-gradient(135deg, {COLORS['secondary']} 0%, #a66630 100%); }}
    .kpi-icon.info {{ background: linear-gradient(135deg, {COLORS['info']} 0%, #8a6ae8 100%); }}
    .kpi-value {{
        font-size: 2rem;
        font-weight: 700;
        color: {COLORS['dark']};
        margin: 0.5rem 0;
    }}
    .kpi-label {{
        font-size: 1rem;
        color: #6c757d;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        font-weight: 600;
    }}

    /* Global font size increase */
    .stMarkdown, .stText, p, span, label {{
        font-size: 1rem !important;
    }}
    h3 {{
        font-size: 1.5rem !important;
    }}
    h4 {{
        font-size: 1.25rem !important;
    }}

    /* Section Title */
    .section-title {{
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 1.5rem;
    }}
    .section-title h3 {{
        margin: 0;
        font-weight: 700;
        color: {COLORS['dark']};
    }}
    .section-icon {{
        width: 36px;
        height: 36px;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.25rem;
    }}

    /* File Badge */
    .file-badge {{
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        background: linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%);
        color: {COLORS['success']};
        padding: 0.5rem 1rem;
        border-radius: 9999px;
        font-size: 0.875rem;
        font-weight: 500;
        margin: 0.25rem;
    }}

    /* Divider */
    .custom-divider {{
        height: 1px;
        background: linear-gradient(90deg, transparent, #dee2e6, transparent);
        margin: 2rem 0;
    }}

    /* Dashboard Card */
    .dashboard-card {{
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 4px 15px rgba(0,0,0,0.08);
        border: 1px solid #dee2e6;
        margin-bottom: 1rem;
    }}
    .dashboard-card h4 {{
        color: {COLORS['dark']};
        font-weight: 600;
        margin-bottom: 1rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid {COLORS['primary']};
    }}

    /* Status Badge */
    .status-fast {{
        background: {COLORS['success']};
        color: white;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
    }}
    .status-slow {{
        background: {COLORS['danger']};
        color: white;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
    }}
    .status-medium {{
        background: {COLORS['warning']};
        color: {COLORS['dark']};
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
    }}

    /* Primary Button - filled */
    button[kind="primary"] {{
        background: {COLORS['primary']} !important;
        border: 2px solid {COLORS['primary']} !important;
        color: white !important;
    }}
    button[kind="primary"]:hover {{
        background: {COLORS['info']} !important;
        border-color: {COLORS['info']} !important;
    }}

    /* Secondary Button - outlined */
    button[kind="secondary"] {{
        background: white !important;
        border: 2px solid {COLORS['primary']} !important;
        color: {COLORS['primary']} !important;
    }}
    button[kind="secondary"]:hover {{
        background: {COLORS['light']} !important;
    }}

    /* Quick Prompt Buttons - uniform size and bold */
    .stButton > button {{
        width: 100% !important;
        min-width: 120px !important;
        height: 44px !important;
        padding: 10px 16px !important;
        font-size: 13px !important;
        font-weight: 700 !important;
        border-radius: 8px !important;
        letter-spacing: 0.3px !important;
        text-transform: uppercase !important;
    }}
    .stButton > button p {{
        margin: 0 !important;
        font-weight: 700 !important;
    }}
</style>
""", unsafe_allow_html=True)

# Header Section
st.markdown("""
<div class="main-header">
    <h1>Data Analysis AI Agent</h1>
    <p>Upload your data, ask questions in natural language, and get intelligent insights with visualizations</p>
</div>
""", unsafe_allow_html=True)

# Load data dictionary
if not os.path.exists('data_dictionary.json'):
    with open('data_dictionary.json', 'w') as f:
        json.dump({}, f)
with open('data_dictionary.json', 'r') as f:
    data_dictionary = json.load(f)

# Get available files
available_files = [f for f in os.listdir("uploads") if f.endswith('.csv')]

# KPI Dashboard Section
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-icon primary">📊</div>
        <div class="kpi-label">Datasets Loaded</div>
        <div class="kpi-value">{len(available_files)}</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    total_rows = 0
    for f in available_files:
        try:
            df = pd.read_csv(os.path.join("uploads", f))
            total_rows += len(df)
        except:
            pass
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-icon success">📈</div>
        <div class="kpi-label">Total Records</div>
        <div class="kpi-value">{total_rows:,}</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    chat_count = 0
    if 'visualisation_chatbot' in st.session_state:
        chat_count = len(st.session_state.visualisation_chatbot.chat_history)
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-icon warning">💬</div>
        <div class="kpi-label">Chat Messages</div>
        <div class="kpi-value">{chat_count}</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    viz_count = 0
    if 'visualisation_chatbot' in st.session_state:
        viz_count = len(st.session_state.visualisation_chatbot.output_image_paths)
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-icon info">📉</div>
        <div class="kpi-label">Visualizations</div>
        <div class="kpi-value">{viz_count}</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown('<div class="custom-divider"></div>', unsafe_allow_html=True)

# Create tabs with modern styling - Added new tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📁 Data Management",
    "💬 AI Chat",
    "📊 Weekly KPI Dashboard",
    "🔄 Product Velocity Monitor",
    "🔧 Debug Console"
])

# ============================================
# TAB 1: DATA MANAGEMENT
# ============================================
with tab1:
    col_left, col_right = st.columns([1.2, 0.8])

    with col_left:
        st.markdown(f"""
        <div class="section-title">
            <div class="section-icon" style="background: linear-gradient(135deg, {COLORS['primary']} 0%, {COLORS['info']} 100%);">📤</div>
            <h3>Upload Your Data</h3>
        </div>
        """, unsafe_allow_html=True)

        # Initialize uploader key in session state
        if 'uploader_key' not in st.session_state:
            st.session_state.uploader_key = 0

        uploaded_files = st.file_uploader(
            "Drag and drop files here or click to browse",
            type=["csv", "xlsx", "xls", "json", "parquet"],
            accept_multiple_files=True,
            help="Supported formats: CSV, Excel (.xlsx, .xls), JSON, Parquet",
            key=f"file_uploader_{st.session_state.uploader_key}"
        )

        if uploaded_files:
            processed_count = 0
            error_count = 0
            processed_files = []

            progress_bar = st.progress(0)
            status_container = st.empty()

            for idx, uploaded_file in enumerate(uploaded_files):
                status_container.info(f"Processing: {uploaded_file.name}...")
                temp_file_path = os.path.join("uploads", f"_temp_{int(time.time())}_{uploaded_file.name}")

                try:
                    with open(temp_file_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())

                    table_name = os.path.splitext(uploaded_file.name)[0]
                    table_name = "".join(c if c.isalnum() or c == "_" else "_" for c in table_name)
                    result = load_any_dataset(temp_file_path, table_name)
                    processed_count += 1
                    processed_files.append(uploaded_file.name)
                except Exception as e:
                    st.error(f"Error processing {uploaded_file.name}: {e}")
                    error_count += 1
                finally:
                    if os.path.exists(temp_file_path):
                        try:
                            os.remove(temp_file_path)
                        except:
                            pass

                progress_bar.progress((idx + 1) / len(uploaded_files))

            status_container.empty()
            progress_bar.empty()

            if processed_count > 0:
                st.success(f"Successfully loaded {processed_count} file(s)!")
            if error_count > 0:
                st.warning(f"{error_count} file(s) had errors.")

            st.session_state.uploader_key += 1
            time.sleep(0.3)
            st.rerun()

    with col_right:
        st.markdown(f"""
        <div class="section-title">
            <div class="section-icon" style="background: linear-gradient(135deg, {COLORS['success']} 0%, #4da876 100%);">📂</div>
            <h3>Active Datasets</h3>
        </div>
        """, unsafe_allow_html=True)

        if available_files:
            for file in available_files:
                st.markdown(f"""
                <div class="file-badge">
                    <span>✓</span>
                    <span>{file}</span>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No datasets loaded yet. Upload files to get started.")

        # Simulated SQL Server Connection
        st.markdown("---")
        st.markdown(f"""
        <div class="section-title">
            <div class="section-icon" style="background: linear-gradient(135deg, {COLORS['secondary']} 0%, #a66630 100%);">🔗</div>
            <h3>SQL Server (Demo)</h3>
        </div>
        """, unsafe_allow_html=True)

        with st.expander("Connect to SQL Server"):
            st.text_input("Server", value="localhost", key="sql_server")
            st.text_input("Database", value="SupermarketDB", key="sql_database")
            st.text_input("Username", value="sa", key="sql_username")
            st.text_input("Password", type="password", key="sql_password")
            if st.button("Test Connection", key="test_sql"):
                with st.spinner("Connecting..."):
                    time.sleep(1)
                    st.success("✓ Connection simulated successfully! (Demo mode)")
                    st.info("In production, this would connect to your SQL Server using pyodbc.")

    st.markdown('<div class="custom-divider"></div>', unsafe_allow_html=True)

    # Data Preview Section
    if available_files:
        st.markdown(f"""
        <div class="section-title">
            <div class="section-icon" style="background: linear-gradient(135deg, {COLORS['secondary']} 0%, #a66630 100%);">👁️</div>
            <h3>Data Preview & Configuration</h3>
        </div>
        """, unsafe_allow_html=True)

        new_descriptions = {}
        file_tabs = st.tabs([f"📊 {f}" for f in available_files])

        for tab, filename in zip(file_tabs, available_files):
            with tab:
                try:
                    df = pd.read_csv(os.path.join("uploads", filename))

                    stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)
                    with stat_col1:
                        st.metric("Rows", f"{len(df):,}")
                    with stat_col2:
                        st.metric("Columns", f"{len(df.columns):,}")
                    with stat_col3:
                        st.metric("Memory", f"{df.memory_usage(deep=True).sum() / 1024:.1f} KB")
                    with stat_col4:
                        missing = df.isnull().sum().sum()
                        st.metric("Missing Values", f"{missing:,}")

                    st.markdown("---")
                    st.markdown("**Data Preview** (First 10 rows)")
                    st.dataframe(df.head(10), height=300)

                    with st.expander("📋 Column Information"):
                        col_info = pd.DataFrame({
                            'Column': df.columns,
                            'Type': df.dtypes.astype(str),
                            'Non-Null Count': df.count(),
                            'Unique Values': df.nunique()
                        })
                        st.dataframe(col_info)

                    current_description = data_dictionary.get(filename, {}).get('description', '')
                    new_descriptions[filename] = st.text_area(
                        "📝 Dataset Description",
                        value=current_description,
                        key=f"description_{filename}",
                        placeholder="Describe your dataset..."
                    )

                    col_btn1, col_btn2 = st.columns([1, 4])
                    with col_btn1:
                        if st.button(f"🗑️ Delete", key=f"delete_{filename}"):
                            os.remove(os.path.join("uploads", filename))
                            if filename in data_dictionary:
                                del data_dictionary[filename]
                                with open('data_dictionary.json', 'w') as f:
                                    json.dump(data_dictionary, f, indent=4)
                            st.rerun()
                except Exception as e:
                    st.error(f"Error loading {filename}: {e}")

        if st.button("💾 Save All Descriptions", type="primary"):
            for filename, description in new_descriptions.items():
                if description:
                    if filename not in data_dictionary:
                        data_dictionary[filename] = {}
                    data_dictionary[filename]['description'] = description
            with open('data_dictionary.json', 'w') as f:
                json.dump(data_dictionary, f, indent=4)
            st.success("Descriptions saved successfully!")

# ============================================
# TAB 2: AI CHAT INTERFACE
# ============================================
def on_submit_user_query(user_query, files_for_analysis_current_session):
    """Process user query through the AI chatbot"""
    if not files_for_analysis_current_session:
        st.warning("Please upload files in the 'Data Management' tab.")
        return

    if 'store_id' in st.session_state and st.session_state['store_id']:
        user_query = f"For store '{st.session_state['store_id']}', {user_query}"

    input_data_list = []
    for file in files_for_analysis_current_session:
        file_path = os.path.abspath(os.path.join("uploads", file))
        if os.path.exists(file_path):
            input_data_list.append(
                InputData(
                    variable_name=file.split('.')[0],
                    data_path=file_path,
                    data_description=data_dictionary.get(file, {}).get('description', '')
                )
            )

    if not input_data_list:
        st.error("No valid data files found.")
        return

    if 'visualisation_chatbot' not in st.session_state:
        st.session_state.visualisation_chatbot = PythonChatbot()

    try:
        st.session_state.visualisation_chatbot.user_sent_message(user_query, input_data=input_data_list)
    except Exception as e:
        st.error(f"Error: {str(e)}")

with tab2:
    files_to_analyze_in_session = [f for f in os.listdir("uploads") if f.endswith('.csv')]
    config_col, chat_col = st.columns([0.3, 0.7])

    with config_col:
        st.markdown(f"""
        <div class="section-title">
            <div class="section-icon" style="background: linear-gradient(135deg, {COLORS['info']} 0%, #8a6ae8 100%);">⚙️</div>
            <h3>Settings</h3>
        </div>
        """, unsafe_allow_html=True)

        st.text_input("Store ID (optional)", key="store_id", placeholder="e.g., Store_001")
        st.markdown("---")

        st.markdown("**Active Datasets:**")
        if files_to_analyze_in_session:
            for f in files_to_analyze_in_session:
                st.markdown(f"✓ `{f}`")
        else:
            st.warning("No datasets available")

        st.markdown("---")
        st.markdown("**Quick Prompts:**")

        quick_prompts = [
            ("Top Products", "Show the top 10 products by total_revenue as a bar chart"),
            ("Sales Trends", "Create a line chart of daily total_revenue over time"),
            ("Low Stock", "Show products where stock_level < reorder_point as a table"),
            ("Slow Movers", "Show products with velocity_status='Slow' in a bar chart"),
            ("Summary", "Give a statistical summary of the dataset"),
            ("By Store", "Compare total revenue by store_id using a bar chart"),
            ("Profit", "Show top 10 products by profit as a horizontal bar chart"),
            ("Categories", "Create a pie chart of revenue by category"),
        ]

        if 'selected_prompt' not in st.session_state:
            st.session_state.selected_prompt = None

        # Row 1 - 4 buttons
        cols1 = st.columns(4)
        for i, col in enumerate(cols1):
            with col:
                label, prompt = quick_prompts[i]
                if st.button(label, key=f"qp_{i}", help=prompt, type="secondary"):
                    st.session_state.selected_prompt = prompt

        # Row 2 - 4 buttons
        cols2 = st.columns(4)
        for i, col in enumerate(cols2):
            with col:
                label, prompt = quick_prompts[i + 4]
                if st.button(label, key=f"qp_{i+4}", help=prompt, type="secondary"):
                    st.session_state.selected_prompt = prompt

        st.markdown("---")
        if st.button("🗑️ Clear Chat", key="clear_chat"):
            if 'visualisation_chatbot' in st.session_state:
                del st.session_state.visualisation_chatbot
            st.session_state.selected_prompt = None
            st.rerun()

    with chat_col:
        st.markdown(f"""
        <div class="section-title">
            <div class="section-icon" style="background: linear-gradient(135deg, {COLORS['primary']} 0%, {COLORS['info']} 100%);">💬</div>
            <h3>AI Chat Interface</h3>
        </div>
        """, unsafe_allow_html=True)

        # Process selected quick prompt
        if st.session_state.selected_prompt and files_to_analyze_in_session:
            prompt_to_send = st.session_state.selected_prompt
            st.session_state.selected_prompt = None
            with st.spinner("Analyzing..."):
                on_submit_user_query(prompt_to_send, files_to_analyze_in_session)
            st.rerun()

        if files_to_analyze_in_session:
            chat_container = st.container(height=550)
            with chat_container:
                if 'visualisation_chatbot' in st.session_state:
                    chatbot = st.session_state.visualisation_chatbot
                    for msg_index, msg in enumerate(chatbot.chat_history):
                        if isinstance(msg, HumanMessage):
                            with st.chat_message("human"):
                                st.markdown(msg.content)
                        elif isinstance(msg, AIMessage):
                            with st.chat_message("assistant"):
                                if msg.content:
                                    st.markdown(msg.content)
                                if msg_index in chatbot.output_image_paths:
                                    for image_path in chatbot.output_image_paths[msg_index]:
                                        try:
                                            pickle_path = os.path.join("images/plotly_figures/pickle", image_path)
                                            if os.path.exists(pickle_path):
                                                with open(pickle_path, "rb") as f:
                                                    fig = pickle.load(f)
                                                st.plotly_chart(fig)
                                        except Exception as e:
                                            st.error(f"Error loading chart: {e}")

                    # Display all recent visualizations from pickle folder
                    pickle_dir = "images/plotly_figures/pickle"
                    if os.path.exists(pickle_dir):
                        pickle_files = sorted(
                            [f for f in os.listdir(pickle_dir) if f.endswith('.pickle')],
                            key=lambda x: os.path.getmtime(os.path.join(pickle_dir, x)),
                            reverse=True
                        )[:5]  # Show last 5 visualizations

                        if pickle_files:
                            st.markdown("---")
                            st.markdown("**Generated Visualizations:**")
                            for pf in pickle_files:
                                try:
                                    with open(os.path.join(pickle_dir, pf), "rb") as f:
                                        fig = pickle.load(f)
                                    st.plotly_chart(fig)
                                except:
                                    pass
                else:
                    st.markdown("""
                    <div style="text-align: center; padding: 3rem 2rem; color: #6c757d;">
                        <div style="font-size: 4rem; margin-bottom: 1rem;">🤖</div>
                        <h3 style="color: #343a40;">Ready to Analyze</h3>
                        <p>Ask questions or click Quick Prompts to start!</p>
                    </div>
                    """, unsafe_allow_html=True)

            # Common tasks dropdown and chat input
            common_tasks = {
                "Select a task...": None,
                "Visualize Key Metrics": "Create visualizations for key metrics in the dataset",
                "Summarize Dataset": "Provide a comprehensive summary of the dataset",
                "Show Correlations": "Show correlations between numeric columns",
                "Analyze Distributions": "Show distribution of all numeric columns",
                "Extract Insights": "What are the key insights from this data?",
                "Detect Outliers": "Identify and visualize outliers in the data",
                "Trend Analysis": "Analyze trends over time in the dataset",
            }

            task_col, input_col = st.columns([1, 3])
            with task_col:
                selected_task = st.selectbox(
                    "Quick Tasks",
                    options=list(common_tasks.keys()),
                    key="common_task_select",
                    label_visibility="collapsed"
                )
                if selected_task != "Select a task..." and common_tasks[selected_task]:
                    st.session_state.selected_prompt = common_tasks[selected_task]
                    st.rerun()

            user_query = st.chat_input(placeholder="Ask about your data...")
            if user_query:
                with st.spinner("Analyzing..."):
                    on_submit_user_query(user_query, files_to_analyze_in_session)
                st.rerun()
        else:
            st.warning("Upload files in Data Management tab to start chatting.")

# ============================================
# TAB 3: WEEKLY KPI DASHBOARD
# ============================================
with tab3:
    st.markdown(f"""
    <div class="section-title">
        <div class="section-icon" style="background: linear-gradient(135deg, {COLORS['primary']} 0%, {COLORS['info']} 100%);">📊</div>
        <h3>Weekly KPI Dashboard</h3>
    </div>
    """, unsafe_allow_html=True)

    if 'supermarket_sales.csv' in available_files:
        try:
            sales_df = pd.read_csv("uploads/supermarket_sales.csv")

            # Calculate KPIs
            total_revenue = sales_df['total_revenue'].sum()
            total_profit = sales_df['profit'].sum()
            total_transactions = len(sales_df)
            avg_order_value = total_revenue / total_transactions if total_transactions > 0 else 0

            # KPI Row
            kpi1, kpi2, kpi3, kpi4 = st.columns(4)
            with kpi1:
                st.metric("Total Revenue", f"${total_revenue:,.2f}", delta="+12.5%")
            with kpi2:
                st.metric("Total Profit", f"${total_profit:,.2f}", delta="+8.3%")
            with kpi3:
                st.metric("Transactions", f"{total_transactions:,}", delta="+15")
            with kpi4:
                st.metric("Avg Order Value", f"${avg_order_value:,.2f}", delta="+2.1%")

            st.markdown("---")

            # Charts row
            chart1, chart2 = st.columns(2)

            with chart1:
                st.markdown('<div class="dashboard-card"><h4>Revenue by Category</h4></div>', unsafe_allow_html=True)
                category_revenue = sales_df.groupby('category')['total_revenue'].sum().reset_index()
                fig1 = px.pie(category_revenue, values='total_revenue', names='category',
                             color_discrete_sequence=[COLORS['primary'], COLORS['info'], COLORS['success'],
                                                     COLORS['secondary'], COLORS['warning']])
                fig1.update_layout(margin=dict(t=20, b=20, l=20, r=20))
                st.plotly_chart(fig1)

            with chart2:
                st.markdown('<div class="dashboard-card"><h4>Daily Sales Trend</h4></div>', unsafe_allow_html=True)
                daily_sales = sales_df.groupby('date')['total_revenue'].sum().reset_index()
                fig2 = px.line(daily_sales, x='date', y='total_revenue',
                              color_discrete_sequence=[COLORS['primary']])
                fig2.update_layout(margin=dict(t=20, b=20, l=20, r=20))
                st.plotly_chart(fig2)

            # Second charts row
            chart3, chart4 = st.columns(2)

            with chart3:
                st.markdown('<div class="dashboard-card"><h4>Top 10 Products by Revenue</h4></div>', unsafe_allow_html=True)
                top_products = sales_df.groupby('product_name')['total_revenue'].sum().nlargest(10).reset_index()
                fig3 = px.bar(top_products, x='total_revenue', y='product_name', orientation='h',
                             color_discrete_sequence=[COLORS['info']])
                fig3.update_layout(margin=dict(t=20, b=20, l=20, r=20), yaxis={'categoryorder':'total ascending'})
                st.plotly_chart(fig3)

            with chart4:
                st.markdown('<div class="dashboard-card"><h4>Revenue by Store</h4></div>', unsafe_allow_html=True)
                store_revenue = sales_df.groupby('store_id')['total_revenue'].sum().reset_index()
                fig4 = px.bar(store_revenue, x='store_id', y='total_revenue',
                             color_discrete_sequence=[COLORS['success']])
                fig4.update_layout(margin=dict(t=20, b=20, l=20, r=20))
                st.plotly_chart(fig4)

        except Exception as e:
            st.error(f"Error generating dashboard: {e}")
    else:
        st.info("Upload 'supermarket_sales.csv' to see the Weekly KPI Dashboard")

# ============================================
# TAB 4: PRODUCT VELOCITY MONITOR
# ============================================
with tab4:
    st.markdown(f"""
    <div class="section-title">
        <div class="section-icon" style="background: linear-gradient(135deg, {COLORS['danger']} 0%, #e03d30 100%);">🔄</div>
        <h3>Product Velocity Monitor</h3>
    </div>
    """, unsafe_allow_html=True)

    if 'supermarket_sales.csv' in available_files:
        try:
            sales_df = pd.read_csv("uploads/supermarket_sales.csv")

            # Velocity summary
            velocity_counts = sales_df.groupby('velocity_status').size()

            vcol1, vcol2, vcol3 = st.columns(3)
            with vcol1:
                fast_count = velocity_counts.get('Fast', 0)
                st.metric("Fast Moving", f"{fast_count}", delta="Good")
            with vcol2:
                medium_count = velocity_counts.get('Medium', 0)
                st.metric("Medium Moving", f"{medium_count}")
            with vcol3:
                slow_count = velocity_counts.get('Slow', 0)
                st.metric("Slow Moving", f"{slow_count}", delta="Alert", delta_color="inverse")

            st.markdown("---")

            # Slow moving products table
            st.subheader("⚠️ Slow Moving Products (Action Required)")
            slow_products = sales_df[sales_df['velocity_status'] == 'Slow'][
                ['product_name', 'category', 'units_per_week', 'stock_level', 'unit_price']
            ].drop_duplicates()
            slow_products = slow_products.sort_values('units_per_week')
            st.dataframe(slow_products)

            st.markdown("---")

            # Fast moving products
            st.subheader("🚀 Fast Moving Products (Top Performers)")
            fast_products = sales_df[sales_df['velocity_status'] == 'Fast'][
                ['product_name', 'category', 'units_per_week', 'stock_level', 'total_revenue']
            ].drop_duplicates()
            fast_products = fast_products.sort_values('units_per_week', ascending=False).head(10)
            st.dataframe(fast_products)

            # Velocity chart
            st.markdown("---")
            st.subheader("📈 Velocity Distribution")
            velocity_by_category = sales_df.groupby(['category', 'velocity_status']).size().unstack(fill_value=0)
            fig = px.bar(velocity_by_category, barmode='group',
                        color_discrete_map={'Fast': COLORS['success'], 'Medium': COLORS['warning'], 'Slow': COLORS['danger']})
            fig.update_layout(margin=dict(t=40, b=40, l=40, r=40))
            st.plotly_chart(fig)

        except Exception as e:
            st.error(f"Error: {e}")
    else:
        st.info("Upload 'supermarket_sales.csv' to monitor product velocity")

# ============================================
# TAB 5: DEBUG CONSOLE
# ============================================
with tab5:
    st.markdown(f"""
    <div class="section-title">
        <div class="section-icon" style="background: linear-gradient(135deg, {COLORS['dark']} 0%, #495057 100%);">🔧</div>
        <h3>Debug Console</h3>
    </div>
    """, unsafe_allow_html=True)

    if 'visualisation_chatbot' in st.session_state:
        col_debug1, col_debug2 = st.columns(2)

        with col_debug1:
            st.markdown("**Session State:**")
            chatbot = st.session_state.visualisation_chatbot
            st.json({
                "chat_messages": len(chatbot.chat_history),
                "visualizations": len(chatbot.output_image_paths),
                "intermediate_steps": len(chatbot.intermediate_outputs),
                "image_paths_dict": {str(k): v for k, v in chatbot.output_image_paths.items()},
                "state_image_paths": chatbot.state.output_image_paths
            })

        with col_debug2:
            st.markdown("**Loaded Files:**")
            st.json(available_files if available_files else [])

        st.markdown("---")
        st.subheader("Intermediate Outputs")
        for i, output in enumerate(st.session_state.visualisation_chatbot.intermediate_outputs):
            with st.expander(f"Step {i+1}", expanded=False):
                if isinstance(output, dict):
                    st.json(output)
                else:
                    st.code(str(output), language="python")
    else:
        st.info("Start a conversation in the AI Chat tab to see debug information.")
