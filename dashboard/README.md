# E-Commerce Sales Analytics: Power BI Project

A Power BI project (PBIP / TMDL / PBIR) built on a Brazilian e-commerce star schema: 112,650 order lines, 98,666 orders, 96,096 customers, 32,951 products and 3,095 sellers, covering Sep 2016 to Sep 2018 (the trading volume is meaningful from Jan 2017 to Aug 2018).

## 1. Open it

1. Double-click **`1_Set_Data_Path.bat`** to set the report's local data folder.
2. Open **`Ecommerce_Sales_Analytics.pbip`** in Power BI Desktop (current version) and click **Refresh**.
   The report imports the CSV files in `dashboard/data`; the pipeline and SQL Server are not required.

If Desktop asks for it: File > Options > Preview features > enable *Power BI Project (.pbip) save option* and *Store semantic model using TMDL format*, then restart.

## 2. Data model (star schema)

| Table | Grain | Rows | Notes |
|---|---|---|---|
| `Fact_Sales` | one order line | 112,650 | price, freight, total value, profit, status, order date, `Is Valid Sale` flag |
| `Dim_Date` | day | 1,461 | 2016-2019, marked as date table, hierarchy Year > Quarter > Month > Day |
| `Dim_Customer` | customer | 96,096 | region, state, city, first/last order, lifetime orders, segment (Repeat / One-time) |
| `Dim_Product` | product | 32,951 | clean category name, dimensions, weight band |
| `Dim_Seller` | seller | 3,095 | region, state, city |
| `_Measures` | n/a | | 40 DAX measures in display folders |

Relationships (all many-to-one, single direction): `Fact_Sales` to `Dim_Date` (Order Date), `Dim_Customer`, `Dim_Product`, `Dim_Seller`. One **inactive** relationship `Dim_Customer[First Order Date]` to `Dim_Date[Date]` powers *New Customers* through `USERELATIONSHIP`.

Added in Power Query: Brazilian macro-region (North, Northeast, Central-West, Southeast, South) for customers and sellers, weight bands, customer segment, quarter / month / year-month labels, cleaned city names, zero-padded zip prefixes, `Is Valid Sale`.

## 3. Dashboards (4 pages, 65 visuals)

1. **Executive Overview**: revenue, profit, margin, orders, AOV, YoY; monthly revenue with margin; revenue vs same month last year; top 10 categories; revenue by region; revenue by weekday.
2. **Product & Category**: product sales, items, active products, avg price, margin, freight %; top 15 categories; treemap; revenue-vs-margin bubble chart; freight % by weight band; category scorecard.
3. **Customers & Geography**: customers, new customers, repeat %, revenue per customer, AOV; top 10 states; freight % by region; repeat vs one-time revenue; active vs new customers by month; top 10 cities.
4. **Sellers & Operations**: active sellers, revenue per seller, top-10 seller concentration, cancellation rate, lost revenue, delivered %; top 10 sellers; order status mix; top seller states; cancellation trend; daily revenue by weekday; seller scorecard.

Every page has dropdown slicers (year, region, category, etc.). Top-N charts use ranking measures (`Top 10 Category Revenue`, ...), so they respond to slicers.

## 4. KPI dictionary

| Measure | Definition |
|---|---|
| Total Revenue | `SUM(Total Value)` = item price + freight, **valid sales only** (cancelled and unavailable orders excluded) |
| Product Sales / Freight Revenue | price part / freight part of revenue |
| Total Profit, Profit Margin % | `SUM(Profit)` and Profit / Revenue |
| Orders, Items Sold | distinct valid orders, valid order lines |
| Avg Order Value | Revenue / Orders |
| Revenue PY, Revenue YoY %, Revenue YTD, Revenue MoM % | time intelligence on `Dim_Date` |
| Customers, New Customers, Repeat Customer %, Revenue per Customer | customer KPIs |
| Active Sellers, Revenue per Seller, Top 10 Sellers Share | seller KPIs and concentration |
| All Orders, Cancellation Rate, Delivered Orders %, Lost Revenue | operations and quality |
| Avg Daily Revenue, Weekend Revenue Share | trading rhythm |

## 5. What the data says (valid sales, BRL)

- **Scale**: revenue 15.74M, profit 4.69M (margin 29.8%), 98.2k orders, AOV 160, 95k customers, 3,053 active sellers.
- **Growth**: Jan-Aug 2018 revenue is **+40%** vs Jan-Aug 2017; AOV is flat (about 160), so growth is volume-driven, not price-driven.
- **Peak**: Black Friday 2017-11-24 alone brought about 178k (a single day), and Nov 2017 is the strongest month of 2017 (about 1.17M).
- **Categories**: top 10 categories give 62% of revenue; the top 5 (health_beauty, watches_gifts, bed_bath_table, sports_leisure, computers_accessories) give 39%. Margins are almost identical across big categories (29-31%), so the profit lever is volume and mix, not pricing.
- **Geography**: Southeast = 65% of revenue, São Paulo state alone 37%. North and Northeast pay the highest freight share (18-19% of revenue vs 13% in the Southeast), which is a conversion risk for remote regions.
- **Retention is the big gap**: only about 3% of customers ordered more than once.
- **Seller concentration**: the top 10% of sellers earn 67% of revenue; the top 20 sellers alone earn 21%.
- **Operations**: 97.8% of orders delivered; cancellation rate 0.47%, with a spike in Feb 2018 (1.05%).
- **Rhythm**: Monday to Wednesday are the strongest days; weekends are about 23% of revenue.

## 6. Assumptions and data notes (read before presenting)

- The CSV files in `dashboard/data` have **no header rows**; column names were inferred from content and verified (all foreign keys match 100%). The customer file is keyed by the unique customer (96,096 rows); its last column is lifetime orders.
- `Profit` is calculated as 30% of the line price and freight because the dbt fact table contains revenue and FX fields but no source profit field. The dashboards label this derived value *Profit* and the assumption should be confirmed before formal use.
- Revenue excludes cancelled and unavailable orders (0.7% of value); they are reported separately as *Lost Revenue*.
- Data is sparse before Jan 2017 (only about 370 lines in Sep-Dec 2016) and ends on 3 Sep 2018, so trend charts start low and end at Aug 2018.
- Dirty city names were cleaned in Power Query (for example "sao paulo / sp", an e-mail address in a city field). 2 products have no weight or dimensions and fall in the "Unknown" weight band.
- `data/*.csv` are the report's source files with the UTF-8 BOM removed.
