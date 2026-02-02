import os
os.environ["STREAMLIT_SERVER_MAX_UPLOAD_SIZE"] = "2000"

import streamlit as st

# Set Streamlit page configuration
st.set_page_config(
    layout="wide",
    page_title="Data Analysis AI Agent",
    page_icon="🤖",
    initial_sidebar_state="expanded"
)

# Initialize session state for model backend
if 'model_backend' not in st.session_state:
    st.session_state.model_backend = "ollama"

# Set environment variable based on session state
os.environ["MODEL_BACKEND"] = st.session_state.model_backend

# Function to check Ollama availability
def check_ollama():
    try:
        import requests
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        return response.status_code == 200
    except:
        return False

# Function to check Gemini API key
def check_gemini():
    api_key = os.environ.get("GOOGLE_API_KEY", "")
    return len(api_key) > 10

# Sidebar branding and navigation
with st.sidebar:
    st.markdown("""
    <style>
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #362ec4 0%, #2a24a0 100%);
        }
        .sidebar-brand {
            text-align: center;
            padding: 1.5rem 1rem;
            margin-bottom: 1rem;
        }
        .sidebar-brand h1 {
            color: white !important;
            -webkit-text-fill-color: white !important;
            font-size: 1.8rem;
            font-weight: 800;
            margin: 0;
            letter-spacing: -0.02em;
        }
        .sidebar-brand p {
            color: rgba(255,255,255,0.8) !important;
            font-size: 1rem;
            margin-top: 0.5rem;
        }
        .sidebar-divider {
            height: 1px;
            background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
            margin: 1.2rem 0;
        }
        .sidebar-section {
            padding: 0.75rem 0;
        }
        .sidebar-section-title {
            color: rgba(255,255,255,0.7) !important;
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            font-weight: 700;
            margin-bottom: 0.75rem;
        }
        [data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] li {
            color: rgba(255,255,255,0.9) !important;
            font-size: 1rem !important;
        }
        .model-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            background: rgba(255,255,255,0.1);
            color: white;
            padding: 0.5rem 1rem;
            border-radius: 9999px;
            font-size: 0.8rem;
            font-weight: 500;
            margin-top: 0.5rem;
        }
        .model-badge .dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
        }
        .dot-green { background: #22c55e; }
        .dot-red { background: #ef4444; }
        .dot-yellow { background: #f59e0b; }
    </style>
    """, unsafe_allow_html=True)

    # Brand header
    st.markdown("""
    <div class="sidebar-brand">
        <div style="font-size: 3rem; margin-bottom: 0.5rem;">🤖</div>
        <h1>Data Analysis AI</h1>
        <p>Intelligent Data Insights</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

    # Model Selection
    st.markdown("""
    <div class="sidebar-section">
        <div class="sidebar-section-title">AI Model</div>
    </div>
    """, unsafe_allow_html=True)

    model_options = {
        "ollama": "Ollama (Local)",
        "gemini": "Google Gemini"
    }

    selected_model = st.selectbox(
        "Select Model",
        options=list(model_options.keys()),
        format_func=lambda x: model_options[x],
        index=0 if st.session_state.model_backend == "ollama" else 1,
        label_visibility="collapsed"
    )

    if selected_model != st.session_state.model_backend:
        st.session_state.model_backend = selected_model
        os.environ["MODEL_BACKEND"] = selected_model
        st.rerun()

    # Check model status
    if st.session_state.model_backend == "ollama":
        ollama_ok = check_ollama()
        if ollama_ok:
            st.markdown("""
            <div class="model-badge">
                <span class="dot dot-green"></span>
                <span>Ollama Connected</span>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="model-badge">
                <span class="dot dot-red"></span>
                <span>Ollama Offline</span>
            </div>
            """, unsafe_allow_html=True)
            st.warning("Start Ollama: `ollama serve`")
    else:
        gemini_ok = check_gemini()
        if gemini_ok:
            st.markdown("""
            <div class="model-badge">
                <span class="dot dot-green"></span>
                <span>Gemini API Ready</span>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="model-badge">
                <span class="dot dot-red"></span>
                <span>No API Key</span>
            </div>
            """, unsafe_allow_html=True)
            api_key = st.text_input("Enter Gemini API Key", type="password")
            if api_key:
                os.environ["GOOGLE_API_KEY"] = api_key
                st.rerun()

    st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

    # Capabilities
    st.markdown("""
    <div class="sidebar-section">
        <div class="sidebar-section-title">Capabilities</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div style="color: rgba(255,255,255,0.8); font-size: 0.85rem; line-height: 1.8;">
        ✓ Natural Language Queries<br>
        ✓ Auto Visualizations<br>
        ✓ Multi-format Upload<br>
        ✓ Pattern Detection<br>
        ✓ KPI Dashboards
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

    # Supported formats
    st.markdown("""
    <div class="sidebar-section">
        <div class="sidebar-section-title">Supported Formats</div>
        <div style="display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 0.5rem;">
            <span style="background: rgba(255,255,255,0.1); color: white; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.75rem;">CSV</span>
            <span style="background: rgba(255,255,255,0.1); color: white; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.75rem;">Excel</span>
            <span style="background: rgba(255,255,255,0.1); color: white; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.75rem;">JSON</span>
            <span style="background: rgba(255,255,255,0.1); color: white; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.75rem;">Parquet</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

# Define pages
data_visualisation_page = st.Page(
    "./Pages/python_visualisation_agent.py",
    title="Data Analysis Dashboard",
    icon="📊",
    default=True
)

# Navigation
pg = st.navigation(
    {
        "AI Agents": [data_visualisation_page]
    },
    position="hidden"
)

pg.run()
