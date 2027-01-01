<div align="center">

# 📊 SalesPulse

**Sales and profitability analytics dashboard**

### [🚀 Open the live app](https://ds-sales-analysis-dashboard.streamlit.app)

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=flat-square&logo=plotly&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)

<img src="salespulse-preview.png" alt="SalesPulse overview with sales and profit trend" width="800">

</div>

---

## Data

| Years | Source |
|---|---|
| 2014–2017 | Superstore, a fictional sample dataset |
| 2018–2026 | **Simulated** by `simulate()` in `sales.py` |

Each simulated month draws whole orders from the same month of the sample years, with an assumed 6% yearly order growth (adjustable in the app). Prices, discounts and margins are copied unchanged, so the simulated years add no new evidence. Choose **Original 2014–2017** in the sidebar to leave them out.

## Key findings

These come from the original 2014–2017 data only.

| Finding | Figure |
|---|---:|
| Total sales and profit, 2014–2017 | $2.30M and $286K (12.5% margin) |
| Sales growth, 2017 on 2016 | +20.4% |
| Loss on order lines discounted above 20% | about $135K |
| Largest loss-making sub-category | Tables, −$17.7K |
| Share of products making 80% of sales | about 23% |

## Features

| Feature | Description |
|---|---|
| Filters | Year, region, segment and category |
| Overview | Monthly trend, sub-category profit, category by region |
| Discounts | Margin by discount level and a discount cap simulator |
| Geography | US state map of sales or profit |
| Products | Best and worst products and sales concentration |
| Customers | Recency, frequency and spend groups with downloads |
| Forecast | Holt-Winters against a seasonal baseline |
| Data range | Sample years, or extended to 2026 with simulated orders |
| Your data | Upload a CSV with the same columns |

## Run locally

```bash
git clone https://github.com/Ojas4git/sales-analysis-dashboard.git
cd sales-analysis-dashboard
pip install -r requirements.txt
streamlit run app.py
```

## Project structure

```text
├── .streamlit/config.toml
├── app.py
├── sales.py
├── Sample - Superstore.csv
├── E-Commerce_sales_analysis.ipynb
├── requirements.txt
└── README.md
```

## Limitations

- Superstore is a fictional sample dataset; years after 2017 are simulated.
- The discount simulator restates past orders; it does not predict how customers would respond.
- The forecast has about 18% monthly error on the last year of data.

## Author

**Ojas Savkar**
[GitHub](https://github.com/Ojas4git)
