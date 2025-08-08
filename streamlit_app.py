import streamlit as st
import polars as pl
import io

st.set_page_config(page_title="Lushful Price Builder", layout="wide")
st.title("🍅 Lushful Daily Price Builder (Phase 1 MVP)")

# --- File Upload ---
st.sidebar.header("📥 Upload Farmer CSVs")
csv1 = st.sidebar.file_uploader("Farmer 1 CSV", type="csv")
csv2 = st.sidebar.file_uploader("Farmer 2 CSV", type="csv")
csv3 = st.sidebar.file_uploader("Farmer 3 CSV", type="csv")

# --- Load mapping + settings ---
mapping = pl.read_csv("mapping.csv")
moq_margin = pl.read_csv("moq_margin.csv")

global_margin = st.sidebar.slider("Global Margin (%)", 0, 100, 20)

# --- Helper functions ---
def load_and_merge(csvs: list[io.BytesIO]) -> pl.DataFrame:
    frames: list[pl.DataFrame] = []
    for file in csvs:
        if file:
            df = pl.read_csv(file)
            df = df.with_columns(pl.lit(getattr(file, "name", "uploaded.csv")).alias("source"))
            frames.append(df)
    return pl.concat(frames, how="vertical") if frames else pl.DataFrame()

def map_item_names(df: pl.DataFrame, mapping_df: pl.DataFrame) -> pl.DataFrame:
    return df.join(mapping_df, how="left", left_on="item_name", right_on="farmer_name")

def apply_moq_and_margin(df: pl.DataFrame, moq_df: pl.DataFrame, default_margin: int | float) -> pl.DataFrame:
    merged = df.join(moq_df, how="left", on="website_name")
    filtered = merged.filter(pl.col("active") == 1)
    with_defaults = filtered.with_columns([
        pl.col("moq").fill_null(500),
        pl.col("margin").fill_null(default_margin),
        pl.col("price").alias("base_price"),
    ])
    with_calcs = with_defaults.with_columns([
        (pl.col("base_price") * (pl.col("moq") / 1000)).alias("price_per_moq"),
        (pl.col("price_per_moq") * (1 + pl.col("margin") / 100)).alias("final_price"),
    ])
    return with_calcs

# --- Process Data ---
if csv1 or csv2 or csv3:
    st.subheader("📊 Processed Output")

    # Load CSVs and merge
    raw_df = load_and_merge([csv1, csv2, csv3])
    if raw_df.is_empty() or not set(["item_name", "price"]).issubset(raw_df.columns):
        st.error("CSV must contain columns: item_name, price")
    else:
        mapped_df = map_item_names(raw_df, mapping)
        final_df = apply_moq_and_margin(mapped_df, moq_margin, global_margin)

        # Group by website item
        result_df = (
            final_df.group_by("website_name")
            .agg([
                pl.col("final_price").mean().alias("final_price"),
                pl.col("moq").first().alias("moq"),
                pl.col("margin").first().alias("margin"),
                pl.col("base_price").mean().alias("base_price"),
            ])
            .sort("website_name")
        )

        st.dataframe(result_df)

        # Download output
        csv_output = result_df.select([
            pl.col("website_name").alias("item_name"),
            pl.col("moq"),
            pl.col("final_price").alias("price"),
        ])
        buf = io.StringIO()
        csv_output.write_csv(buf)
        csv_bytes = buf.getvalue().encode("utf-8")
        st.download_button("📥 Download Price CSV", data=csv_bytes, file_name="website_prices.csv", mime="text/csv")

# --- Admin Panel ---
st.sidebar.header("⚙️ Manage Items")
admin_action = st.sidebar.radio("Action", ["Add New Item", "Edit MOQ/Margin", "Hide/Unhide Item"])

with st.sidebar.form(key="admin_form"):
    website_name = st.text_input("Website Item Name")
    moq = st.number_input("MOQ (grams)", min_value=100, step=50)
    margin = st.slider("Margin (%)", 0, 100, 20)
    submit = st.form_submit_button("Save")

    if submit and website_name:
        exists_df = moq_margin.filter(pl.col("website_name") == website_name)
        if exists_df.is_empty():
            new_row = pl.DataFrame({
                "website_name": [website_name],
                "moq": [moq],
                "margin": [margin],
                "active": [1],
            })
            moq_margin = pl.concat([moq_margin, new_row], how="vertical")
            st.success("Item added!")
        else:
            moq_margin = moq_margin.with_columns([
                pl.when(pl.col("website_name") == website_name).then(pl.lit(moq)).otherwise(pl.col("moq")).alias("moq"),
                pl.when(pl.col("website_name") == website_name).then(pl.lit(margin)).otherwise(pl.col("margin")).alias("margin"),
            ])
            st.success("Item updated!")

        moq_margin.write_csv("moq_margin.csv")

# --- Show mapping / margin editors ---
with st.expander("🔎 View/Edit Mapping CSV"):
    st.dataframe(mapping)

with st.expander("🔎 View/Edit MOQ + Margin Table"):
    st.dataframe(moq_margin)

st.markdown("---")
st.caption("Built by Lushful with ❤️ and AI")