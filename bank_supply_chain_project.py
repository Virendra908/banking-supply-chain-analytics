#!/usr/bin/env python
# coding: utf-8

# In[6]:


try:
    from IPython.display import display
except ImportError:
    def display(obj):
        print(obj)


import os
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid")
# CHANGE THIS PATH to the folder containing your eight CSV files.
DATA_PATH = r"D:\Banking supply chain"
# All charts and result CSV files will be saved here.
OUTPUT_PATH = os.path.join(DATA_PATH, "analysis_outputs")
CHART_PATH = os.path.join(OUTPUT_PATH, "charts")
os.makedirs(CHART_PATH, exist_ok=True)
# Reproducible chart defaults
plt.rcParams["figure.figsize"] = (10, 5)
plt.rcParams["figure.dpi"] = 110
print("Libraries and folders are ready.")

# In[7]:


# Read the CSV files into Pandas DataFrames.
# If a file is missing, the error will identify its path.
vendors = pd.read_csv(os.path.join(DATA_PATH, "vendors.csv"))
products = pd.read_csv(os.path.join(DATA_PATH, "products.csv"))
branches = pd.read_csv(os.path.join(DATA_PATH, "branches.csv"))
purchase_orders = pd.read_csv(os.path.join(DATA_PATH, "purchase_orders.csv"))
purchase_order_items = pd.read_csv(os.path.join(DATA_PATH, "purchase_order_items.csv"))
deliveries = pd.read_csv(os.path.join(DATA_PATH, "deliveries.csv"))
inventory_movements = pd.read_csv(os.path.join(DATA_PATH, "inventory_movements.csv"))
inventory_snapshots = pd.read_csv(os.path.join(DATA_PATH, "inventory_snapshots.csv"))
datasets = {
 "vendors": vendors,
 "products": products,
 "branches": branches,
 "purchase_orders": purchase_orders,
 "purchase_order_items": purchase_order_items,
 "deliveries": deliveries,
 "inventory_movements": inventory_movements,
 "inventory_snapshots": inventory_snapshots
}
for name, df in datasets.items():

    print(f"{name:25s} {df.shape[0]:>7,} rows x {df.shape[1]} columns")
print("All datasets loaded.")

# In[8]:


# Review shape, column names, data types, missing values,
# duplicate rows and sample records before changing any data.
for name, df in datasets.items():
 print("\\n" + "=" * 70)
 print("TABLE:", name)
 print("SHAPE:", df.shape)
 print("COLUMNS:", df.columns.tolist())
 print("\\nDATA TYPES:")
 print(df.dtypes)
 print("\\nMISSING VALUES:")
 print(df.isna().sum())
 print("\\nEXACT DUPLICATE ROWS:", df.duplicated().sum())
 display(df.head(3))
# Build one compact data-quality report.
quality_rows = []
for name, df in datasets.items():
 for col in df.columns:
    quality_rows.append({
 "table": name,
 "column": col,
 "dtype": str(df[col].dtype),
 "missing_count": int(df[col].isna().sum()),
 "missing_pct": round(df[col].isna().mean() * 100, 2),
 "distinct_values": int(df[col].nunique(dropna=True))
 })
quality_report = pd.DataFrame(quality_rows)
display(quality_report)
quality_report.to_csv(
 os.path.join(OUTPUT_PATH, "data_quality_report.csv"), index=False
)
# Visualize missing values by table.
missing_by_table = pd.Series({
 name: int(df.isna().sum().sum()) for name, df in datasets.items()
}).sort_values(ascending=False)
ax = missing_by_table.plot(kind="bar", color="steelblue")
ax.set_title("Missing Values by Dataset")
ax.set_xlabel("Dataset")
ax.set_ylabel("Number of missing cells")
plt.xticks(rotation=35, ha="right")
plt.tight_layout()
plt.savefig(os.path.join(CHART_PATH, "01_missing_values.png"))
plt.show()


# In[9]:


# Keep raw DataFrames unchanged where possible.
# Remove only exact duplicate rows. Do not drop rows just because
# a date is missing: a blank actual delivery date can mean pending.
datasets = {
 "vendors": vendors.drop_duplicates().copy(),
 "products": products.drop_duplicates().copy(),
 "branches": branches.drop_duplicates().copy(),
 "purchase_orders": purchase_orders.drop_duplicates().copy(),
 "purchase_order_items": purchase_order_items.drop_duplicates().copy(),
 "deliveries": deliveries.drop_duplicates().copy(),
 "inventory_movements": inventory_movements.drop_duplicates().copy(),
 "inventory_snapshots": inventory_snapshots.drop_duplicates().copy()
}
vendors = datasets["vendors"]
products = datasets["products"]
branches = datasets["branches"]
purchase_orders = datasets["purchase_orders"]
purchase_order_items = datasets["purchase_order_items"]
deliveries = datasets["deliveries"]
inventory_movements = datasets["inventory_movements"]
inventory_snapshots = datasets["inventory_snapshots"]
# Convert known date columns if they exist.
date_map = {
 "purchase_orders": ["order_date"],
 "deliveries": ["expected_date", "actual_delivery_date"],
 "inventory_movements": ["movement_date"],
 "inventory_snapshots": ["snapshot_date"]
}
for table_name, date_cols in date_map.items():
 df = datasets[table_name]
for col in date_cols:
 if col in df.columns:
     df[col] = pd.to_datetime(df[col], errors="coerce")
# Show date conversion results.
for table_name, date_cols in date_map.items():
 df = datasets[table_name]
 for col in date_cols:
      if col in df.columns:
            print(table_name, col, "missing/invalid:", df[col].isna().sum())
# Numeric conversion helper: invalid text becomes NaN for investigation.
def convert_numeric(df, columns):
 for col in columns:
      if col in df.columns:
          df[col] = pd.to_numeric(df[col], errors="coerce")
convert_numeric(
 purchase_order_items,
 ["quantity", "ordered_quantity", "order_quantity",
 "unit_price", "purchase_price", "price"]
)
convert_numeric(
 inventory_snapshots,
 ["stock_quantity", "quantity_on_hand", "stock_on_hand",
 "closing_stock"]
)
# Do not automatically replace negative quantities/prices.
# Flag them so the analyst can investigate their meaning.
print("Cleaning and date conversion completed.")

# In[10]:


# The CSV column names can vary. This helper searches a list of
# acceptable names and stops with a useful error if a required field
# cannot be found. Edit candidate lists if your headers differ.
def find_col(df, candidates, table_name, required=True):
 lookup = {str(c).strip().lower(): c for c in df.columns}
 for candidate in candidates:
     if candidate.lower() in lookup:
        return lookup[candidate.lower()]
 if required:
     raise ValueError(
 f"Cannot find a required column in {table_name}. "
 f"Tried {candidates}. Actual columns: {df.columns.tolist()}"
 )
 return None
C = {}
# Purchase order header
C["po_id"] = find_col(
 purchase_orders, ["po_id", "purchase_order_id"], "purchase_orders"
)
C["po_vendor"] = find_col(
 purchase_orders, ["vendor_id", "vendor_number"], "purchase_orders"
)
C["po_date"] = find_col(
 purchase_orders, ["order_date", "purchase_date"], "purchase_orders"
)
C["po_status"] = find_col(
 purchase_orders, ["status", "po_status", "order_status"],
 "purchase_orders", required=False
)
# Purchase order lines
C["item_po"] = find_col(
 purchase_order_items, ["po_id", "purchase_order_id"],
 "purchase_order_items"
)
C["item_product"] = find_col(
 purchase_order_items, ["product_id", "product_code"],
 "purchase_order_items"
)
C["quantity"] = find_col(
 purchase_order_items,
 ["quantity", "ordered_quantity", "order_quantity"],
 "purchase_order_items"
)
C["unit_price"] = find_col(
 purchase_order_items, ["unit_price", "purchase_price", "price"],
 "purchase_order_items"
)
# Vendor master
C["vendor_id"] = find_col(
 vendors, ["vendor_id", "vendor_number"], "vendors"
)
C["vendor_name"] = find_col(
    vendors, ["vendor_name", "name", "supplier_name"], "vendors"
)
C["vendor_rating"] = find_col(
 vendors, ["vendor_rating", "rating"], "vendors", required=False
)
# Product master
C["product_id"] = find_col(
 products, ["product_id", "product_code"], "products"
)
C["product_name"] = find_col(
 products, ["product_name", "name", "product_description"],
 "products", required=False
)
C["standard_cost"] = find_col(
 products, ["standard_unit_cost", "unit_cost", "standard_cost"],
 "products", required=False
)
C["reorder_level"] = find_col(
 products, ["reorder_level_default", "reorder_level"],
 "products", required=False
)
C["holding_rate"] = find_col(
 products, ["holding_cost_rate_annual", "holding_cost_rate"],
 "products", required=False
)
# Deliveries
C["delivery_po"] = find_col(
 deliveries, ["po_id", "purchase_order_id"], "deliveries"
)
C["expected_date"] = find_col(
 deliveries, ["expected_date", "promised_date"], "deliveries"
)
C["actual_date"] = find_col(
 deliveries, ["actual_delivery_date", "delivered_date"], "deliveries"
)
C["shipping_cost"] = find_col(
 deliveries,
 ["shipping_cost", "freight_cost", "delivery_cost", "logistics_cost"],
 "deliveries", required=False
)
# Inventory snapshot
C["snapshot_branch"] = find_col(
 inventory_snapshots, ["branch_id", "branch_code"],
 "inventory_snapshots"
)
C["snapshot_product"] = find_col(
 inventory_snapshots, ["product_id", "product_code"],
 "inventory_snapshots"
)
C["snapshot_date"] = find_col(
 inventory_snapshots, ["snapshot_date"], "inventory_snapshots"
)
C["stock_qty"] = find_col(
 inventory_snapshots,
 ["stock_quantity", "quantity_on_hand", "stock_on_hand", "closing_stock"],
 "inventory_snapshots"
)
display(pd.DataFrame(
 [{"business_field": k, "actual_column": v} for k, v in C.items()]
))


# In[11]:


# BUSINESS ANALYSIS BASE:
# Join purchase order header (one row per PO) to line items
# (one or more rows per PO). Validate the relationship to prevent
# accidental many-to-many duplication.
po = purchase_orders.copy()
items = purchase_order_items.copy()
# Exclude cancelled/rejected purchase orders from this ordered-spend view.
# Keep pending/partially received orders unless the business definition
# specifically says otherwise.
if C["po_status"]:
 cancelled_mask = (
 po[C["po_status"]].astype(str).str.strip().str.lower()
 .isin(["cancelled", "canceled", "rejected"])
 )
 po_for_analysis = po.loc[~cancelled_mask].copy()
else:
 po_for_analysis = po.copy()
# Check PO identifier uniqueness before joining.
if po_for_analysis[C["po_id"]].duplicated().any():
 raise ValueError("Purchase order header has duplicate PO IDs. Investigate before merging.")

procurement = items.merge(
 po_for_analysis,
 left_on=C["item_po"],
 right_on=C["po_id"],
 how="inner",
 validate="many_to_one"
)
# Convert to numeric and flag invalid/negative data.
procurement[C["quantity"]] = pd.to_numeric(
 procurement[C["quantity"]], errors="coerce"
)
procurement[C["unit_price"]] = pd.to_numeric(
 procurement[C["unit_price"]], errors="coerce"
)
invalid_lines = procurement[
 procurement[C["quantity"]].isna()
 | procurement[C["unit_price"]].isna()
 | (procurement[C["quantity"]] < 0)
 | (procurement[C["unit_price"]] < 0)
].copy()
print("Invalid procurement lines to investigate:", len(invalid_lines))
# Calculate ordered line value. This is not proof of invoice-paid spend
# or goods actually received.
valid_lines = procurement[
 procurement[C["quantity"]].notna()
 & procurement[C["unit_price"]].notna()
 & (procurement[C["quantity"]] >= 0)
 & (procurement[C["unit_price"]] >= 0)
].copy()
valid_lines["ordered_value"] = (
 valid_lines[C["quantity"]] * valid_lines[C["unit_price"]]
)
print("Procurement analysis rows:", len(valid_lines))
print("Ordered procurement value:", round(valid_lines["ordered_value"].sum(), 2))

# In[12]:


# QUESTION 1:
# Which vendors receive the highest procurement value?
# Is spending concentrated among a small number of suppliers?
vendor_spend = (
 valid_lines.groupby(C["po_vendor"], as_index=False)
 .agg(
 ordered_value=("ordered_value", "sum"),
 line_count=("ordered_value", "size")
 )
)
vendor_spend = vendor_spend.merge(
 vendors[[C["vendor_id"], C["vendor_name"]]],
 left_on=C["po_vendor"],
 right_on=C["vendor_id"],
 how="left",
 validate="many_to_one"
)
total_ordered_value = vendor_spend["ordered_value"].sum()
vendor_spend["spend_share_pct"] = (
 vendor_spend["ordered_value"] / total_ordered_value * 100
)
vendor_spend = vendor_spend.sort_values("ordered_value", ascending=False)
vendor_spend["cumulative_spend_share_pct"] = (
 vendor_spend["spend_share_pct"].cumsum()
)
top5_share = vendor_spend.head(5)["spend_share_pct"].sum()
print("Total ordered value:", round(total_ordered_value, 2))
print("Top five vendor share (%):", round(top5_share, 2))
display(vendor_spend.head(10))
plt.figure(figsize=(11, 6))
sns.barplot(
 data=vendor_spend.head(10),
 x="ordered_value", y=C["vendor_name"], color="steelblue"
)
plt.title("Top 10 Vendors by Ordered Procurement Value")
plt.xlabel("Ordered value (INR)")
plt.ylabel("Vendor")
plt.tight_layout()
plt.savefig(os.path.join(CHART_PATH, "02_vendor_spend.png"))
plt.show()
# Interpretation:
# A high top-five share is a supplier concentration signal to investigate.
# It does not automatically mean the bank should switch suppliers.


# In[13]:


# QUESTION 2:
# Are different suppliers charging different prices for the same product?
# Calculate weighted average price by product and vendor.
vendor_product_price = (
 valid_lines.groupby(
 [C["item_product"], C["po_vendor"]], as_index=False
 )
 .agg(
 total_quantity=(C["quantity"], "sum"),
 total_value=("ordered_value", "sum")
 )
)
vendor_product_price["weighted_avg_unit_price"] = (
 vendor_product_price["total_value"]
 / vendor_product_price["total_quantity"].replace(0, np.nan)
)
price_spread = (
 vendor_product_price.groupby(C["item_product"])
 .agg(
 lowest_vendor_price=("weighted_avg_unit_price", "min"),
 highest_vendor_price=("weighted_avg_unit_price", "max"),
 number_of_vendors=(C["po_vendor"], "nunique")
 )
 .reset_index()
)
price_spread["price_difference"] = (
 price_spread["highest_vendor_price"]
 - price_spread["lowest_vendor_price"]
)
price_spread["price_variation_pct"] = (
 price_spread["price_difference"]
 / price_spread["lowest_vendor_price"].replace(0, np.nan) * 100
)
# Only products supplied by at least two vendors can be benchmarked.
price_spread = price_spread[
 price_spread["number_of_vendors"] >= 2
].sort_values("price_variation_pct", ascending=False)
display(price_spread)
plt.figure(figsize=(11, 6))
sns.barplot(
 data=price_spread,
 x=C["item_product"], y="price_variation_pct",
 color="darkorange"
)
plt.title("Price Variation Across Vendors by Product")
plt.xlabel("Product ID")
plt.ylabel("Highest-to-lowest price difference (%)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig(os.path.join(CHART_PATH, "03_product_price_variation.png"))
plt.show()
# Interpretation:
# Large price spreads are negotiation leads, not automatic proof of overcharging.
# Compare specification, quality, quantity discounts and delivery terms.


# In[14]:


# QUESTION 3:
# Which branch-product combinations may have low or high stock?
# Use the latest available snapshot and product reorder thresholds.
# This is an initial screening, not a confirmed excess-stock calculation.
inventory = inventory_snapshots.copy()
inventory[C["snapshot_date"]] = pd.to_datetime(
 inventory[C["snapshot_date"]], errors="coerce"
)
latest_date = inventory[C["snapshot_date"]].max()
latest_inventory = inventory[
 inventory[C["snapshot_date"]] == latest_date
].copy()
latest_inventory[C["stock_qty"]] = pd.to_numeric(
 latest_inventory[C["stock_qty"]], errors="coerce"
)
# Add product cost and reorder threshold where available.
product_cols = [C["product_id"]]
for optional_key in ["product_name", "standard_cost", "reorder_level", "holding_rate"]:
 if C.get(optional_key):
     product_cols.append(C[optional_key])
     product_master = products[product_cols].drop_duplicates(
 subset=[C["product_id"]]
)
latest_inventory = latest_inventory.merge(
 product_master,
 left_on=C["snapshot_product"],
 right_on=C["product_id"],
 how="left",
 validate="many_to_one"
)
if C["standard_cost"]:
 latest_inventory[C["standard_cost"]] = pd.to_numeric(
 latest_inventory[C["standard_cost"]], errors="coerce"
 )
 latest_inventory["inventory_value"] = (
 latest_inventory[C["stock_qty"]] * latest_inventory[C["standard_cost"]]
 )
if C["reorder_level"]:
 latest_inventory[C["reorder_level"]] = pd.to_numeric(
 latest_inventory[C["reorder_level"]], errors="coerce"
 )
 latest_inventory["stock_screen"] = np.select(
 [
 latest_inventory[C["stock_qty"]] < latest_inventory[C["reorder_level"]],
 latest_inventory[C["stock_qty"]] > 2 * latest_inventory[C["reorder_level"]]
 ],
 ["Below reorder level", "Above 2x reorder level"],
 default="Between screening thresholds"
 )
 display(latest_inventory["stock_screen"].value_counts())
# Branch inventory value
if "inventory_value" in latest_inventory.columns:
 branch_inventory = (
 latest_inventory.groupby(C["snapshot_branch"], as_index=False)
 ["inventory_value"].sum()
 .sort_values("inventory_value", ascending=False)
 )
 display(branch_inventory.head(15))
 plt.figure(figsize=(11, 6))
 sns.barplot(
 data=branch_inventory.head(15),
 x="inventory_value", y=C["snapshot_branch"],
 color="seagreen"
 )
 plt.title("Top Branches by Inventory Value")
 plt.xlabel("Inventory value (INR)")
 plt.ylabel("Branch")
 plt.tight_layout()
 plt.savefig(os.path.join(CHART_PATH, "04_branch_inventory_value.png"))
 plt.show()
# Inventory value and holding cost estimate
if "inventory_value" in latest_inventory.columns and C["holding_rate"]:
 latest_inventory[C["holding_rate"]] = pd.to_numeric(
 latest_inventory[C["holding_rate"]], errors="coerce"
 )
 latest_inventory["estimated_annual_holding_cost"] = (
 latest_inventory["inventory_value"] * latest_inventory[C["holding_rate"]]
 )
 estimated_holding_cost = latest_inventory[
 "estimated_annual_holding_cost"
 ].sum()
 print("Estimated annual holding cost (snapshot-based):",
 round(estimated_holding_cost, 2))
# Important:
# To confirm excess stock, compare stock with actual usage/consumption,
# lead time, demand variability and service-level targets. A reorder
# threshold alone cannot prove that stock is excessive

# In[15]:


# QUESTION 4:
# Which vendors have more late deliveries?
# Join delivery records to purchase orders to identify each vendor.
delivery = deliveries.copy()
delivery[C["expected_date"]] = pd.to_datetime(
 delivery[C["expected_date"]], errors="coerce"
)
delivery[C["actual_date"]] = pd.to_datetime(
 delivery[C["actual_date"]], errors="coerce"
)
delivery["delay_days"] = (
 delivery[C["actual_date"]] - delivery[C["expected_date"]]
).dt.days
# Exclude records with no actual delivery date from the completed-delivery
# on-time denominator. Keep them separately as pending/unknown.
completed = delivery[
 delivery[C["actual_date"]].notna()
 & delivery[C["expected_date"]].notna()
].copy()
completed["is_late"] = completed["delay_days"] > 0
completed["is_on_time_or_early"] = completed["delay_days"] <= 0
delivery_vendor = completed.merge(
 po[[C["po_id"], C["po_vendor"]]],
 left_on=C["delivery_po"],
 right_on=C["po_id"],
 how="left",
 validate="many_to_one"
)
vendor_delivery = (
 delivery_vendor.groupby(C["po_vendor"], as_index=False)
 .agg(
 completed_deliveries=("delay_days", "count"),
 late_deliveries=("is_late", "sum"),
 average_delay_days=("delay_days", "mean"),
 on_time_or_early=("is_on_time_or_early", "sum")
 )
)
vendor_delivery["on_time_or_early_pct"] = (
 vendor_delivery["on_time_or_early"]
 / vendor_delivery["completed_deliveries"] * 100
)
vendor_delivery = vendor_delivery.merge(
 vendors[[C["vendor_id"], C["vendor_name"]]],
 left_on=C["po_vendor"], right_on=C["vendor_id"],
 how="left", validate="many_to_one"
).sort_values("on_time_or_early_pct")
print("Records without an actual delivery date:", delivery[C["actual_date"]].isna().sum())
display(vendor_delivery)
plt.figure(figsize=(11, 6))
sns.barplot(
 data=vendor_delivery,
 x="on_time_or_early_pct", y=C["vendor_name"],
 color="mediumpurple"
)
plt.title("Vendor On-time or Early Delivery Rate")
plt.xlabel("On-time or early deliveries (%)")
plt.ylabel("Vendor")
plt.xlim(0, 100)
plt.tight_layout()
plt.savefig(os.path.join(CHART_PATH, "05_vendor_delivery_performance.png"))
plt.show()
# Interpretation:
# This metric counts early and exactly-on-time deliveries as successful.
# Missing actual dates are not classified as on-time or late

# In[16]:


# QUESTION 5:
# Where might the bank reduce costs?
# First inspect shipping cost if the delivery file contains it.
if C["shipping_cost"]:
 delivery[C["shipping_cost"]] = pd.to_numeric(
 delivery[C["shipping_cost"]], errors="coerce"
 )
 total_logistics_cost = delivery[C["shipping_cost"]].sum()
 print("Total recorded logistics cost:",
 round(total_logistics_cost, 2))
 plt.figure(figsize=(10, 5))
 sns.histplot(
 data=delivery, x=C["shipping_cost"],
 bins=25, kde=True, color="teal"
 )
 plt.title("Distribution of Delivery / Shipping Cost")
 plt.xlabel("Shipping cost (INR)")
 plt.ylabel("Number of delivery records")
 plt.tight_layout()
 plt.savefig(os.path.join(CHART_PATH, "06_shipping_cost_distribution.png"))
 plt.show()

else:
 total_logistics_cost = np.nan
 print("No recognized shipping cost column was found.")
# Scenario analysis: assume 5% reduction in eligible ordered procurement value.
# This is a hypothetical scenario, not realized or guaranteed savings.
procurement_saving_assumption = 0.05
potential_procurement_savings = (
 total_ordered_value * procurement_saving_assumption
)
print("Illustrative procurement savings at 5%:",
 round(potential_procurement_savings, 2))
# If holding cost was calculated in the inventory section, estimate
# a separate 10% holding-cost reduction scenario.
if "estimated_holding_cost" in globals():
 potential_holding_savings = estimated_holding_cost * 0.10
 print("Illustrative holding-cost savings at 10%:",
 round(potential_holding_savings, 2))
# Do not add procurement savings, holding cost savings and logistics
# savings unless their definitions and periods are compatible.
# Avoid double-counting overlapping cost categories.


# In[17]:


# Aggregate ordered procurement value by order month.
# The date comes from the purchase order header, while line values
# come from purchase_order_items.
valid_lines["order_month"] = pd.to_datetime(
 valid_lines[C["po_date"]], errors="coerce"
).dt.to_period("M").astype(str)
monthly_procurement = (
 valid_lines.groupby("order_month", as_index=False)
 ["ordered_value"].sum()
 .sort_values("order_month")
)
display(monthly_procurement)
plt.figure(figsize=(12, 5))
sns.lineplot(
 data=monthly_procurement,
 x="order_month", y="ordered_value",
 marker="o"
)
plt.title("Monthly Ordered Procurement Value")
plt.xlabel("Order month")
plt.ylabel("Ordered value (INR)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig(os.path.join(CHART_PATH, "07_monthly_procurement.png"))
plt.show()


# In[18]:


# ABC classification ranks products by inventory value.
# A common illustrative rule is:
# A: cumulative value share up to 80%
# B: next 15% (up to 95%)
# C: remaining 5%
# These cut-offs are business conventions and can be adjusted.
if "inventory_value" in latest_inventory.columns:
 abc = (
 latest_inventory.groupby(C["snapshot_product"], as_index=False)
 ["inventory_value"].sum()
 .sort_values("inventory_value", ascending=False)
 )
 total_inv_value = abc["inventory_value"].sum()
 if total_inv_value > 0:
    abc["value_share_pct"] = abc["inventory_value"] / total_inv_value * 100
    abc["cumulative_share_pct"] = abc["value_share_pct"].cumsum()
    abc["ABC_class"] = np.select(
 [
 abc["cumulative_share_pct"] <= 80,
 abc["cumulative_share_pct"] <= 95
 ],
 ["A", "B"],
 default="C"
 )
 display(abc)
 plt.figure(figsize=(11, 5))
 sns.barplot(
 data=abc, x=C["snapshot_product"],
 y="inventory_value", hue="ABC_class",
 dodge=False
 )
 plt.title("ABC Inventory Classification by Product")
 plt.xlabel("Product ID")
 plt.ylabel("Inventory value (INR)")
 plt.xticks(rotation=45)
 plt.tight_layout()
 plt.savefig(os.path.join(CHART_PATH, "08_abc_inventory.png"))
 plt.show()
else:
 print("ABC analysis skipped: inventory value could not be calculated.")

# In[19]:


# ABC classification ranks products by inventory value.
# A common illustrative rule is:
# A: cumulative value share up to 80%
# B: next 15% (up to 95%)
# C: remaining 5%
# These cut-offs are business conventions and can be adjusted.
if "inventory_value" in latest_inventory.columns:
 abc = (
 latest_inventory.groupby(C["snapshot_product"], as_index=False)
 ["inventory_value"].sum()
 .sort_values("inventory_value", ascending=False)
 )
 total_inv_value = abc["inventory_value"].sum()
 if total_inv_value > 0:
   abc["value_share_pct"] = abc["inventory_value"] / total_inv_value * 100
   abc["cumulative_share_pct"] = abc["value_share_pct"].cumsum()
   abc["ABC_class"] = np.select(
   [
 abc["cumulative_share_pct"] <= 80,
 abc["cumulative_share_pct"] <= 95
 ],
 ["A", "B"],
 default="C"
 )
 display(abc)
 plt.figure(figsize=(11, 5))
 sns.barplot(
 data=abc, x=C["snapshot_product"],

 y="inventory_value", hue="ABC_class",
 dodge=False
 )
 plt.title("ABC Inventory Classification by Product")
 plt.xlabel("Product ID")
 plt.ylabel("Inventory value (INR)")
 plt.xticks(rotation=45)
 plt.tight_layout()
 plt.savefig(os.path.join(CHART_PATH, "08_abc_inventory.png"))
 plt.show()
else:
 print("ABC analysis skipped: inventory value could not be calculated.")

# In[ ]:





# In[20]:


import os

OUTPUT_PATH = r"D:\Banking supply chain\powerbi_cleaned_data"

os.makedirs(OUTPUT_PATH, exist_ok=True)

print("Export folder created successfully!")

    

# In[21]:


datasets = {
    "vendors": vendors,
    "products": products,
    "branches": branches,
    "purchase_orders": purchase_orders,
    "purchase_order_items": purchase_order_items,
    "deliveries": deliveries,
    "inventory_movements": inventory_movements,
    "inventory_snapshots": inventory_snapshots
}

# In[23]:


import os

OUTPUT_PATH = r"D:\Banking supply chain\powerbi_cleaned_data"

os.makedirs(OUTPUT_PATH, exist_ok=True)

for name, df in datasets.items():
    file_path = os.path.join(OUTPUT_PATH, name + "_clean.csv")
    df.to_csv(file_path, index=False)

    print(name, "exported successfully!")

# In[25]:


# %whos  (IPython-only magic, removed)

# In[28]:


filtered_datasets = {
    "procurement_detail": valid_lines,
    "invalid_procurement_records": invalid_lines,
    "latest_inventory": latest_inventory,
    "completed_deliveries": completed
}

import os

os.makedirs(OUTPUT_PATH, exist_ok=True)

for name, df in filtered_datasets.items():

    file_path = os.path.join(OUTPUT_PATH, name + ".csv")

    df.to_csv(file_path, index=False)

    print(f"{name} exported successfully! Rows: {len(df)}")

# In[29]:


for file in os.listdir(OUTPUT_PATH):
    print(file)

# In[ ]:



