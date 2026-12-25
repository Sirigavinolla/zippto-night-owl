# Zippto Night Owl
Are late-night orders making or losing money?

**Dashboard:** https://zippto-night-owl-lcwv7vmsbwjx79qtr9kmke.streamlit.app
**Report:** [Report.pdf](Report.pdf)

## Result
Night orders lose Rs 21.52 each, while day orders earn Rs 97.17.
Stop free night delivery, pause nights in Gurugram and Hyderabad, and trial a delivery fee in Bengaluru and Mumbai.

## Files
- `zippto_analysis.py`: data cleaning and the 12 business questions
- `experiment.py`: free delivery vs control
- `streamlit_app.py`: dashboard
- `dashboard_data.csv.gz`: cleaned data used by the dashboard
- `report.pdf`: CFO memo and full report

## How to run
1. Download the dataset from the India AI Open brief and unzip it into this folder.
2. `pip install pandas numpy`
3. `python zippto_analysis.py`
4. `python experiment.py`
