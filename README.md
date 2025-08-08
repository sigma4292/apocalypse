# Lushful Price Builder (Streamlit)

## Quickstart

1. Create and activate a Python 3.10+ environment.
2. Install deps:
   
   ```bash
   pip install -r requirements.txt
   ```
3. Run the app:
   
   ```bash
   streamlit run streamlit_app.py --server.headless true --server.port 8501
   ```
4. In the app, upload farmer CSVs with columns `item_name,price`.

## Data files
- `mapping.csv`: Columns `farmer_name,website_name`
- `moq_margin.csv`: Columns `website_name,moq,margin,active`

Optional sample farmer CSVs are under `samples/`.
