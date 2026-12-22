# Banking Supply Chain & Procurement Cost Optimization

Analysis of bank procurement, delivery and inventory data using Python, Pandas and Power BI, to find where cost and supply risk sit.

![Executive Summary](executive_summary.png)

## Business questions
1. How dependent is spend on a few vendors?
2. How much do unit prices differ across vendors?
3. Which branch-product records need reordering?
4. How reliable are vendor deliveries?
5. What could cost reduction scenarios be worth?

## Key findings
- Ordered value is ₹3,116 Cr across 5,000 purchase orders and 20 vendors.
- The top 5 vendors hold 28.8% of ordered value; the top 10 hold 54.6%.
- 416 of 1,500 branch-product records (27.7%) are below reorder level.
- 50.3% of completed deliveries were on time or early.
- A 5% procurement saving scenario is worth ₹155.8 Cr (an assumption, not a realised saving).

## Workflow
Raw CSV files → cleaning and analysis in Python (Pandas) → data model and DAX in Power BI → 6-page dashboard

## Dashboard
| Vendors | Pricing |
|---|---|
| ![Vendors](vendors.png) | ![Pricing](pricing.png) |
| **Inventory** | **Delivery** |
| ![Inventory](inventory.png) | ![Delivery](delivery.png) |

![Savings](savings.png)

## Files
| File | Purpose |
|---|---|
| `bank_supply_chain_project.py` | Cleaning and analysis script |
| Jupyter notebook | Step-by-step analysis |
| `banking_supply_chain_final.pbix` | Power BI dashboard |
| `PowerBI_charts.pdf` | Dashboard pages as PDF |

## How to run
1. `pip install pandas matplotlib jupyter`
2. Place the CSV files where the script expects them, then run `python bank_supply_chain_project.py`.
3. Open the `.pbix` file in Power BI Desktop.

## Limitations
- Ordered value is not paid spend.
- Stock flags use the latest snapshot only and are screening signals, not confirmed shortages.
- Savings figures are illustrative.
