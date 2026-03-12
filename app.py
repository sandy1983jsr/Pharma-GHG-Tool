import streamlit as st
import pandas as pd
import plotly.express as px

# Page configuration
st.set_page_config(
    page_title="Pharma Manufacturing GHG Tool",
    page_icon="🌱",
    layout="wide"
)

st.title("🌱 Pharmaceutical Manufacturing GHG Emissions Tool")
st.markdown("Upload production data to estimate Scope 2 emissions from electricity and steam.")

# Sidebar
st.sidebar.header("Emission Factors")

electricity_ef = st.sidebar.number_input(
    "Electricity Emission Factor (kgCO2/kWh)",
    value=0.82
)

steam_ef = st.sidebar.number_input(
    "Steam Emission Factor (kgCO2/kg)",
    value=0.18
)

st.sidebar.markdown("---")

st.sidebar.info(
"""
Cleaning Constants

Electricity consumption = **196.25 kWh/hour**

Steam consumption = **330 kg/hour**
"""
)

# Upload product master
st.subheader("Upload Product Master Data")

product_file = st.file_uploader(
    "Upload Product Details Excel",
    type=["xlsx"]
)

# Upload schedule
st.subheader("Upload Production Schedule")

schedule_file = st.file_uploader(
    "Upload Production Schedule Excel",
    type=["xlsx"]
)

if product_file and schedule_file:

    product_df = pd.read_excel(product_file)
    schedule_df = pd.read_excel(schedule_file)

    st.success("Files uploaded successfully")

    # Merge datasets
    df = schedule_df.merge(
        product_df,
        on="Product_code",
        how="left"
    )

    # Manufacturing energy
    df["Manufacturing_Electricity_kWh"] = (
        df["Electricity_kWh_per_hour"] * df["Running_hours"]
    )

    df["Manufacturing_Steam_kg"] = (
        df["Steam_kg_per_hour"] * df["Running_hours"]
    )

    # Cleaning energy
    df["Cleaning_Electricity_kWh"] = (
        df["Cleaning_time"] * 196.25
    )

    df["Cleaning_Steam_kg"] = (
        df["Cleaning_time"] * 330
    )

    # Total energy
    df["Total_Electricity_kWh"] = (
        df["Manufacturing_Electricity_kWh"]
        + df["Cleaning_Electricity_kWh"]
    )

    df["Total_Steam_kg"] = (
        df["Manufacturing_Steam_kg"]
        + df["Cleaning_Steam_kg"]
    )

    # Emissions
    df["Electricity_Emissions_kgCO2"] = (
        df["Total_Electricity_kWh"] * electricity_ef
    )

    df["Steam_Emissions_kgCO2"] = (
        df["Total_Steam_kg"] * steam_ef
    )

    df["Total_Emissions_tCO2"] = (
        df["Electricity_Emissions_kgCO2"]
        + df["Steam_Emissions_kgCO2"]
    ) / 1000

    # KPIs
    st.subheader("Key Metrics")

    total_emissions = df["Total_Emissions_tCO2"].sum()
    total_electricity = df["Total_Electricity_kWh"].sum()
    total_steam = df["Total_Steam_kg"].sum()

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Emissions (tCO2)", round(total_emissions,2))
    col2.metric("Total Electricity (kWh)", round(total_electricity,0))
    col3.metric("Total Steam (kg)", round(total_steam,0))

    st.markdown("---")

    # Emissions by product
    product_emissions = (
        df.groupby("Product_name")["Total_Emissions_tCO2"]
        .sum()
        .reset_index()
    )

    fig1 = px.bar(
        product_emissions,
        x="Product_name",
        y="Total_Emissions_tCO2",
        title="Emissions by Product",
        color="Total_Emissions_tCO2",
        template="plotly_white"
    )

    st.plotly_chart(fig1, use_container_width=True)

    # Emissions by date
    date_emissions = (
        df.groupby("Date")["Total_Emissions_tCO2"]
        .sum()
        .reset_index()
    )

    fig2 = px.line(
        date_emissions,
        x="Date",
        y="Total_Emissions_tCO2",
        title="Emissions by Production Date",
        template="plotly_white"
    )

    st.plotly_chart(fig2, use_container_width=True)

    # Manufacturing vs Cleaning
    cleaning = df["Cleaning_Electricity_kWh"].sum()
    manufacturing = df["Manufacturing_Electricity_kWh"].sum()

    energy_mix = pd.DataFrame({
        "Source": ["Manufacturing","Cleaning"],
        "Electricity_kWh":[manufacturing,cleaning]
    })

    fig3 = px.pie(
        energy_mix,
        names="Source",
        values="Electricity_kWh",
        title="Manufacturing vs Cleaning Electricity Consumption"
    )

    st.plotly_chart(fig3, use_container_width=True)

    st.markdown("---")

    st.subheader("Detailed Calculation Table")

    st.dataframe(df)

    # Download button
    csv = df.to_csv(index=False)

    st.download_button(
        "Download Results CSV",
        csv,
        "GHG_emissions_results.csv",
        "text/csv"
    )

else:
    st.info("Please upload both Excel files to run the analysis.")
