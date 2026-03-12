import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Pharma Manufacturing GHG Tool",
    page_icon="🌱",
    layout="wide"
)

st.title("🌱 Pharmaceutical Manufacturing GHG Emissions Tool")
st.write("Upload Excel files to calculate projected Scope 2 emissions from electricity and steam.")

# -------------------------
# Helper function
# -------------------------

def clean_columns(df):
    df.columns = (
        df.columns
        .str.strip()
        .str.replace(" ", "_")
        .str.replace("-", "_")
        .str.lower()
    )
    return df


# -------------------------
# Sidebar Inputs
# -------------------------

st.sidebar.header("Emission Factors")

electricity_ef = st.sidebar.number_input(
    "Electricity Emission Factor (kgCO2/kWh)",
    value=0.82
)

steam_ef = st.sidebar.number_input(
    "Steam Emission Factor (kgCO2/kg)",
    value=0.18
)

st.sidebar.info(
"""
Cleaning constants

Electricity = **196.25 kWh/hour**

Steam = **330 kg/hour**
"""
)

# -------------------------
# File Upload
# -------------------------

st.subheader("Upload Excel Files")

product_file = st.file_uploader(
    "Upload Product Details",
    type=["xlsx"]
)

schedule_file = st.file_uploader(
    "Upload Production Schedule",
    type=["xlsx"]
)

if product_file and schedule_file:

    # -------------------------
    # Read files
    # -------------------------

    product_df = pd.read_excel(product_file)
    schedule_df = pd.read_excel(schedule_file)

    product_df = clean_columns(product_df)
    schedule_df = clean_columns(schedule_df)

    # Preview data
    with st.expander("Preview Uploaded Files"):
        st.write("Product Master")
        st.dataframe(product_df.head())

        st.write("Production Schedule")
        st.dataframe(schedule_df.head())

    # -------------------------
    # Validate columns
    # -------------------------

    required_product_cols = [
        "product_code",
        "running_hours",
        "electricity_kwh_per_hour",
        "steam_kg_per_hour",
        "batch_size_kg"
    ]

    for col in required_product_cols:
        if col not in product_df.columns:
            st.error(f"Missing column in Product file: {col}")
            st.stop()

    if "product_code" not in schedule_df.columns:
        st.error("Production schedule must contain column: product_code")
        st.stop()

    # -------------------------
    # Merge datasets
    # -------------------------

    df = schedule_df.merge(
        product_df,
        on="product_code",
        how="left",
        suffixes=("_schedule", "_product")
    )

    # Ensure product_name exists
    if "product_name_schedule" in df.columns:
        df["product_name"] = df["product_name_schedule"]

    elif "product_name_product" in df.columns:
        df["product_name"] = df["product_name_product"]

    else:
        df["product_name"] = df["product_code"]

    # Cleaning time default
    if "cleaning_time" not in df.columns:
        df["cleaning_time"] = 0

    # Convert date
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # -------------------------
    # Manufacturing Energy
    # -------------------------

    df["manufacturing_electricity_kwh"] = (
        df["electricity_kwh_per_hour"] * df["running_hours"]
    )

    df["manufacturing_steam_kg"] = (
        df["steam_kg_per_hour"] * df["running_hours"]
    )

    # -------------------------
    # Cleaning Energy
    # -------------------------

    df["cleaning_electricity_kwh"] = df["cleaning_time"] * 196.25
    df["cleaning_steam_kg"] = df["cleaning_time"] * 330

    # -------------------------
    # Total Energy
    # -------------------------

    df["total_electricity_kwh"] = (
        df["manufacturing_electricity_kwh"]
        + df["cleaning_electricity_kwh"]
    )

    df["total_steam_kg"] = (
        df["manufacturing_steam_kg"]
        + df["cleaning_steam_kg"]
    )

    # -------------------------
    # Emissions
    # -------------------------

    df["electricity_emissions_kg"] = df["total_electricity_kwh"] * electricity_ef
    df["steam_emissions_kg"] = df["total_steam_kg"] * steam_ef

    df["total_emissions_tco2"] = (
        df["electricity_emissions_kg"]
        + df["steam_emissions_kg"]
    ) / 1000

    # -------------------------
    # Emission Intensity
    # -------------------------

    df["emissions_per_kg_product"] = (
        df["total_emissions_tco2"] / df["batch_size_kg"]
    )

    # -------------------------
    # KPIs
    # -------------------------

    st.subheader("Key Metrics")

    total_emissions = df["total_emissions_tco2"].sum()
    total_electricity = df["total_electricity_kwh"].sum()
    total_steam = df["total_steam_kg"].sum()

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Emissions (tCO₂)", round(total_emissions, 2))
    col2.metric("Electricity Consumption (kWh)", round(total_electricity, 0))
    col3.metric("Steam Consumption (kg)", round(total_steam, 0))

    st.divider()

    # -------------------------
    # Emissions by Product
    # -------------------------

    product_emissions = (
        df.groupby("product_name")["total_emissions_tco2"]
        .sum()
        .reset_index()
    )

    fig1 = px.bar(
        product_emissions,
        x="product_name",
        y="total_emissions_tco2",
        title="Emissions by Product",
        color="total_emissions_tco2",
        template="plotly_white"
    )

    st.plotly_chart(fig1, use_container_width=True)

    # -------------------------
    # Emissions by Date
    # -------------------------

    if "date" in df.columns:

        date_emissions = (
            df.groupby("date")["total_emissions_tco2"]
            .sum()
            .reset_index()
        )

        fig2 = px.line(
            date_emissions,
            x="date",
            y="total_emissions_tco2",
            title="Daily Emissions",
            template="plotly_white"
        )

        st.plotly_chart(fig2, use_container_width=True)

    # -------------------------
    # Cleaning vs Manufacturing
    # -------------------------

    energy_mix = pd.DataFrame({

        "Source": ["Manufacturing", "Cleaning"],

        "Electricity_kWh": [
            df["manufacturing_electricity_kwh"].sum(),
            df["cleaning_electricity_kwh"].sum()
        ]

    })

    fig3 = px.pie(
        energy_mix,
        names="Source",
        values="Electricity_kWh",
        title="Manufacturing vs Cleaning Electricity"
    )

    st.plotly_chart(fig3, use_container_width=True)

    # -------------------------
    # Detailed Table
    # -------------------------

    st.subheader("Detailed Results")

    st.dataframe(df)

    # -------------------------
    # Download Results
    # -------------------------

    csv = df.to_csv(index=False)

    st.download_button(
        label="Download Results CSV",
        data=csv,
        file_name="ghg_emissions_results.csv",
        mime="text/csv"
    )

else:
    st.info("Upload both Excel files to start analysis.")
