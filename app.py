# st20375091 - CMP7005 PRAC1 - Hypertension patterns app
# Run in the Codespaces terminal with:  streamlit run app.py

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Hypertension patterns", layout="wide")


# ---------- Load the cleaned data ----------
# Streamlit re-runs this whole file every time someone clicks something.
# @st.cache_data stops it re-reading the CSV each time.
@st.cache_data
def load_data():
    df = pd.read_csv("data/hypertension_clean.csv")

    # A CSV file forgets the category order, so put it back
    orders = {
        "Age_Band": ["18-39", "40-74", "75+"],
        "BMI_Band": ["Underweight", "Healthy", "Overweight", "Obese"],
        "Waist_Status": ["Healthy", "Raised"],
        "Physical_Activity": ["Sedentary", "Light", "Moderate", "Active"],
        "Salt_Intake": ["Low", "Normal", "High", "Very High", "Not recorded"],
        "Alcohol_Consumption": ["Occasional", "Moderate", "Heavy", "Not recorded"],
        "Smoking_Status": ["Never", "Former", "Current"],
        "Stress_Level": ["Low", "Moderate", "High", "Very High", "Not recorded"],
        "Sleep_Band": ["Under 7", "7 to 9", "Over 9"],
        "Glucose_Band": ["Normal", "Pre-diabetes", "Diabetes range"],
        "UK_BP_Category": ["Low", "Ideal", "Pre-high", "Stage 1", "Stage 2", "Severe"],
    }
    for column, order in orders.items():
        df[column] = pd.Categorical(df[column], categories=order, ordered=True)
    return df


# Same function as in the notebook (2c), but the data is passed in,
# so it works on the filtered patients too
def rates_by(data, column):
    groups = data.groupby(column, observed=True)
    table = pd.DataFrame({
        "Patients": groups["Hypertension_Flag"].count(),
        "US rate (%)": (groups["Hypertension_Flag"].mean() * 100).round(1),
        "UK rate (%)": (groups["UK_Hypertension_Flag"].mean() * 100).round(1),
    }).reset_index()
    return table


# Grouped bar chart: US and UK rate side by side for each group
def rate_chart(table, column, label):
    fig = px.bar(table, x=column, y=["US rate (%)", "UK rate (%)"], barmode="group",
                 text_auto=True,
                 labels={column: label, "value": "Hypertension rate (%)", "variable": "Definition"})
    st.plotly_chart(fig)


df = load_data()


# ---------- Sidebar filters (dropdowns) ----------
st.sidebar.header("Filters")
gender_choice = st.sidebar.selectbox("Gender", ["All", "Female", "Male"])
age_choice = st.sidebar.selectbox("Age band", ["All", "18-39", "40-74", "75+"])

filtered = df
if gender_choice != "All":
    filtered = filtered[filtered["Gender"] == gender_choice]
if age_choice != "All":
    filtered = filtered[filtered["Age_Band"] == age_choice]

st.sidebar.write(f"Patients shown: {len(filtered)}")


# ---------- Title and warning ----------
st.title("Hypertension patterns in 5,000 patients")
st.write("Which patient characteristics go with higher hypertension rates? "
         "Rates are shown under the US definition (130/80 mmHg) and the UK definition (140/90 mmHg).")
st.warning("This app shows patterns in a dataset. It is not a diagnostic tool "
           "and must not be used to make decisions about individual patients.")


# ---------- Section 1: Data overview ----------
st.header("1. Data overview")

us_rate = round(filtered["Hypertension_Flag"].mean() * 100, 1)
uk_rate = round(filtered["UK_Hypertension_Flag"].mean() * 100, 1)
women = (filtered["Gender"] == "Female").sum()
men = (filtered["Gender"] == "Male").sum()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Patients", len(filtered))
col2.metric("Hypertension (US 130/80)", f"{us_rate}%")
col3.metric("Hypertension (UK 140/90)", f"{uk_rate}%")
col4.metric("Women / Men", f"{women} / {men}")
st.caption(f"Ages {filtered['Age'].min()} to {filtered['Age'].max()}.")

st.subheader("Patients in each UK blood pressure group")
uk_groups = filtered["UK_BP_Category"].value_counts(sort=False).reset_index()
fig = px.bar(uk_groups, x="UK_BP_Category", y="count", text_auto=True,
             labels={"UK_BP_Category": "UK blood pressure group", "count": "Number of patients"})
st.plotly_chart(fig)

# REWRITE these points in your own words before submitting
with st.expander("How the data was prepared"):
    st.markdown("""
- Missing alcohol, salt and stress answers were labelled "Not recorded".
- Missing measurements (waist, sleep, blood tests) were left blank, not guessed.
- Unusual values were checked and kept, because they were realistic.
- Blood tests were converted to UK units (mmol/L and µmol/L).
- Patients were put into NHS groups for age, BMI, waist, sleep and glucose.
- Blood pressure was re-grouped using UK (NICE) thresholds.
""")


# ---------- Section 2: Explore patterns ----------
st.header("2. Explore patterns")

# Name people see -> column name in the data
options = {
    "Age band": "Age_Band",
    "Gender": "Gender",
    "BMI band": "BMI_Band",
    "Waist": "Waist_Status",
    "Physical activity": "Physical_Activity",
    "Salt intake": "Salt_Intake",
    "Alcohol": "Alcohol_Consumption",
    "Smoking": "Smoking_Status",
    "Stress": "Stress_Level",
    "Sleep (hours a night)": "Sleep_Band",
    "Family history of hypertension": "Family_History_HTN",
    "Fasting glucose": "Glucose_Band",
}
choice = st.selectbox("Choose a patient characteristic", list(options.keys()))
column = options[choice]

table = rates_by(filtered, column)
rate_chart(table, column, choice)
st.dataframe(table, hide_index=True)

# Plain-English summary: highest vs lowest group, under each definition
# (unknowns and groups under 100 patients left out, as in the notebook)
compare = table[table[column] != "Not recorded"]
compare = compare[compare["Patients"] >= 100]
if len(compare) >= 2:
    for name in ["US", "UK"]:
        rate = name + " rate (%)"
        highest = compare.loc[compare[rate].idxmax()]
        lowest = compare.loc[compare[rate].idxmin()]
        difference = round(highest[rate] - lowest[rate], 1)
        st.info(f"{name} definition: highest {highest[column]} ({highest[rate]}%), "
                f"lowest {lowest[column]} ({lowest[rate]}%), "
                f"difference {difference} percentage points.")
else:
    st.info("Not enough groups with 100 or more patients to compare with these filters.")


# ---------- Section 3: Activity within the same BMI group ----------
st.header("3. Does activity still matter within the same BMI group?")
st.write("Compares activity levels among patients with a similar BMI. "
         "Underweight is left out because the group is small.")

bmi_choice = st.selectbox("BMI band", ["Healthy", "Overweight", "Obese"])
same_bmi = filtered[filtered["BMI_Band"] == bmi_choice]
activity_table = rates_by(same_bmi, "Physical_Activity")
rate_chart(activity_table, "Physical_Activity", "Physical activity")
st.dataframe(activity_table, hide_index=True)


# ---------- Section 4: The UK Pre-high group ----------
st.header("4. The UK 'Pre-high' group")

pre_high = filtered[filtered["UK_BP_Category"] == "Pre-high"]
us_only = pre_high["Hypertension_Flag"].sum()
st.write(f"{len(pre_high)} patients are Pre-high (120/80 to 139/89 mmHg). "
         f"{us_only} of them count as hypertensive under the US definition but not the UK one.")

measures = {"Age": "Age", "BMI": "BMI", "Waist (cm)": "Waist_Circumference_cm"}
measure_choice = st.selectbox("Compare UK blood pressure groups by", list(measures.keys()))
measure = measures[measure_choice]

medians = filtered.groupby("UK_BP_Category", observed=True)[measure].median().round(1).reset_index()
fig = px.bar(medians, x="UK_BP_Category", y=measure, text_auto=True,
             labels={"UK_BP_Category": "UK blood pressure group", measure: f"Median {measure_choice}"})
st.plotly_chart(fig)
st.caption("The median is the middle value when patients are lined up from lowest to highest.")


# ---------- Limitations ----------
# REWRITE these points in your own words before submitting
st.header("Limitations")
st.markdown("""
- The hypertension label was made from the blood pressure readings, so blood pressure cannot explain it.
- Each patient was measured once; one reading does not confirm hypertension.
- These are patterns, not causes. For example, former smokers' higher rate is largely explained by their older age.
- Some measurements were missing, and those patients are left out of those charts.
- The data has no ethnicity, so the men's waist cut-off (94 cm) was used for all men.
- The UK definition has fewer cases (603 patients), so rates in small groups are less reliable.
- Groups were compared by rates only, without formal statistical tests.
""")

st.caption("st20375091 · CMP7005 PRAC1 · Cardiff Metropolitan University")