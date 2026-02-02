# Agentic Data Analysis

An AI-powered data analysis agent with a beautiful modern UI. Upload your data, ask questions in natural language, and get intelligent insights with visualizations.

## Demo

### Screenshots

![Data Management & Upload](assets/UI_Dashboard.png)

![AI Chat Interface](assets/UI_AI_Chat_Interface.png)

![KPI Dashboard](assets/UI_for_Product_Monitoring.png)

### Video Demo

[![Watch Demo](assets/video_thumbnail.png)](https://youtu.be/oMZRmC5xFL0)

> Click image above to watch the demo video

## Features

### Core Capabilities
- **Natural Language Queries**: Ask questions about your data in plain English
- **Auto Visualizations**: Automatic chart generation with Plotly
- **Multi-format Support**: CSV, Excel (.xlsx, .xls), JSON, Parquet
- **Pattern Detection**: AI-powered data pattern recognition
- **KPI Dashboards**: Real-time metrics and analytics

### AI Models
- **Google Gemini**: Cloud-based AI (Gemini 2.0 Flash, 1.5 Pro, 1.5 Flash)
- **Ollama (Local)**: Run models locally for privacy

### UI Features
- **Bootstrap Color Theme**: Professional color palette
- **5-Tab Interface**:
  1. **Data Management**: Upload files, SQL Server connection (demo)
  2. **AI Chat**: Natural language queries with Quick Prompts
  3. **Weekly KPI Dashboard**: Revenue, profit, transactions charts
  4. **Product Velocity Monitor**: Fast/Medium/Slow product tracking
  5. **Debug Console**: Session state inspection

### Quick Prompts
Pre-configured analysis buttons:
- Top Products by Revenue
- Sales Trends Over Time
- Low Stock Alerts
- Slow Moving Products
- Statistical Summary
- Store Comparison
- Profit Analysis
- Category Breakdown

## Installation

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure AI Model

**Option A: Google Gemini (Recommended)**
```bash
export GOOGLE_API_KEY="your-google-api-key"
```

For rate limit handling, add multiple keys:
```bash
export GOOGLE_API_KEY_2="your-second-key"
export GOOGLE_API_KEY_3="your-third-key"
```

Get API keys at: https://aistudio.google.com/apikey

**Option B: Ollama (Local)**
```bash
# Install Ollama from https://ollama.ai
ollama serve
ollama pull llama3
```

### 3. Run Application
```bash
streamlit run data_analysis_streamlit_app.py --server.maxUploadSize 2000
```

## Sample Data

The repository includes sample data for testing:

**supermarket_sales.csv** (100 transactions)
- transaction_id, date, store_id, product_id, product_name
- category, subcategory, brand, unit_price, quantity_sold
- total_revenue, cost_price, profit, stock_level, reorder_point
- units_per_week, velocity_status (Fast/Medium/Slow)
- customer_id, payment_method, region

**inventory_status.csv** (50 products)
- product_id, product_name, category, current_stock
- reorder_point, max_stock, stock_status (OK/Critical)
- last_restock_date, supplier, lead_time_days
- unit_cost, storage_location, expiry_date, days_until_expiry

## Architecture

```
AgenticDataAnalysis/
├── data_analysis_streamlit_app.py  # Main app with sidebar
├── style.css                        # Bootstrap-themed CSS
├── Pages/
│   ├── python_visualisation_agent.py  # Dashboard UI
│   ├── backend.py                      # Chatbot logic
│   ├── messages.py                     # Message classes
│   └── graph/
│       ├── nodes.py          # Gemini API calls
│       ├── tools.py          # Python execution tool
│       ├── model_config.py   # API key management
│       └── state.py          # Agent state
├── uploads/                  # Dataset storage
├── data_dictionary.json      # Dataset descriptions
└── CHANGELOG.md              # Version history
```


## Architecture: Loop Agent (ReAct Pattern)

```
User Query → Model → Tool Call → Execute Python → Model → Response
                ↑___________________________|
                        (loops until done)
```

- **Type**: Single agent with tool-use loop
- **Pattern**: Reasoning + Acting (ReAct)
- **Flow**: Model decides → executes code → reviews output → responds or loops

## Why This AI Agent

**Challenge**: Most business owners and users focus on running their business, not writing SQL or Python. They have valuable data but need technical support to extract insights.

**Solution**: This agent bridges the gap — ask questions in plain English, get charts and answers instantly.

| Feature | Business Impact |
|---------|-----------------|
| Velocity Monitoring | Know what sells fast/slow → optimize stock orders |
| Low Stock Alerts | Prevent stockouts → no lost sales |
| Trend Analysis | Spot patterns → better demand forecasting |
| Self-service Analytics | No waiting for IT → faster decisions |

**For inventory management**: Knowing slow movers prevents dead stock; knowing fast movers prevents stockouts. Both directly impact cash flow and customer satisfaction.

## Deployment (GCP with Docker & Kubernetes)

### 1. Build Docker Image
```bash
# Dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "data_analysis_streamlit_app.py", "--server.port=8501"]

# Build and push
docker build -t gcr.io/PROJECT_ID/data-analysis-agent .
docker push gcr.io/PROJECT_ID/data-analysis-agent
```

### 2. Deploy to GKE
```bash
# Create cluster
gcloud container clusters create agent-cluster --zone us-central1-a --num-nodes 2

# Apply deployment
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
```

### 3. Kubernetes Manifests
```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: data-analysis-agent
spec:
  replicas: 2
  selector:
    matchLabels:
      app: data-analysis-agent
  template:
    metadata:
      labels:
        app: data-analysis-agent
    spec:
      containers:
      - name: agent
        image: gcr.io/PROJECT_ID/data-analysis-agent
        ports:
        - containerPort: 8501
        env:
        - name: GOOGLE_API_KEY
          valueFrom:
            secretKeyRef:
              name: api-secrets
              key: gemini-key
---
# service.yaml
apiVersion: v1
kind: Service
metadata:
  name: agent-service
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 8501
  selector:
    app: data-analysis-agent
```

### 4. Access Application
```bash
kubectl get service agent-service  # Get external IP
```

