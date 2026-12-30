---
title: CROPCAST Methodology and Limitations
audience: Farmers, horticulture/agriculture officers, FPOs, and administrators using CROPCAST AI in Telangana and Andhra Pradesh
language_notes: English. Plain-language explanation of methods, labels, and limits for retrieval and user-facing answers.
source: Curated general guidance compiled for CROPCAST AI; verify scheme/agronomy specifics with official sources (state horticulture/agriculture departments, KVK, scheme portals).
---

# CROPCAST Methodology and Limitations

## What CROPCAST Does
CROPCAST AI is a tomato crop-glut early-warning and decision-support platform for Telangana and Andhra Pradesh. It brings together farmer crop registrations, mandi price and arrival history, weather information, and forecast models to warn when expected arrivals may be unusually high and prices may come under pressure. It is designed to help farmers, officers, and FPOs plan planting, harvesting, market choice, grading, transport, and buyer discussions earlier. It does not buy produce, guarantee a buyer, fix prices, or replace local market knowledge. Every forecast should be read with its data label, date, market, and uncertainty band before any decision is taken.

## Farmer Registrations
Farmer registrations record information such as crop, variety where known, location, sowing or transplanting dates, and expected harvest period. When many farmers in an area register accurately and update changes, CROPCAST can estimate whether harvests are likely to bunch in the same weeks. Registration coverage is currently unknown: if few farmers register, or dates are wrong or not updated, the system may miss a coming glut or warn when supply is actually manageable. Officers and FPOs can improve quality by helping farmers register each planting block separately and correct dates after transplanting. Registration data should be used for planning and alerts, with respect for farmer privacy.

## Mandi Price and Arrival History
CROPCAST uses mandi price and arrival history to learn seasonal patterns: when arrivals usually rise, how modal prices have moved, and how unusual a forecast period looks compared with similar periods. Modal price is generally more useful than minimum or maximum price for judging the typical market. Historical patterns help, but they cannot capture every sudden change in weather, transport, festivals, buyer demand, or arrivals from other regions. Data quality depends on timely and accurate market reporting. When real data feeds are not connected, CROPCAST must label data as SAMPLE_DEMO and users must not treat it as live mandi fact.

## Weather Information
Weather affects tomato growth, harvest timing, fruit quality, road transport, and market arrivals. Heavy rain can delay picking and transport or damage fruit; heat can speed ripening and increase losses; dry conditions can affect irrigation and crop development. CROPCAST may use weather information alongside registrations and market history to adjust expectations and explain risk. Weather forecasts themselves are uncertain and can differ across a district, so they should not be read as exact promises for a single farm. Farmers should also follow official weather warnings for safety and crop protection. A glut alert combined with bad weather is a signal to contact buyers and plan transport early.

## Forecasts and Uncertainty Bands
CROPCAST forecasts estimate future arrivals and prices as ranges, shown with uncertainty bands, rather than as single certain numbers. A wider band means the future is less certain and planning should allow for both better and worse outcomes. Forecasts become less reliable further into the future and when input data is sparse, old, or labelled SAMPLE_DEMO. A forecast price is not a guaranteed price, an offer to buy, or a promise that a mandi will pay that amount for a particular lot. Compare the forecast with recent modal prices, expected arrivals, your grade, transport and commission costs, and buyer information before deciding where and when to sell.

## Risk Engine Thresholds
The CROPCAST risk engine uses the Supply Index, which is forecast arrivals divided by the seasonal median arrivals for a comparable period, multiplied by 100. Risk is MODERATE when forecast arrivals exceed the 75th percentile (p75) of comparable seasonal arrivals. Risk is HIGH when forecast arrivals exceed the 90th percentile (p90) and the price trend is falling. These thresholds are heuristic warning rules chosen to prompt planning; they are not calibrated probabilities, so HIGH does not mean a specific percentage chance of a price crash. Officers should review local registrations, market reports, and weather before issuing strong advisories based on a risk level.

## Data Labels: SAMPLE_DEMO Versus Real
CROPCAST labels data so users know what they are seeing. SAMPLE_DEMO means demonstration or sample data used to show how the system works; it is not live evidence about today's mandi, weather, or farmer registrations, and decisions with real money should not rest on it alone. Real data should state its source, market, and date or update time, and users should check whether it is current. If a screen, alert, or answer does not show a clear label and date, treat it cautiously and ask an officer or administrator. Never present SAMPLE_DEMO forecasts to farmers as live forecasts or guaranteed prices.

## Key Limitations
CROPCAST currently works with sample data labelled SAMPLE_DEMO, so its present forecasts demonstrate the system rather than prove real-world accuracy. Registration coverage is unknown, mandi reporting can be delayed or incomplete, weather forecasts are uncertain, and sudden demand, transport, or policy changes may not be captured. The risk engine is heuristic and not a calibrated probability model. Forecasts are not guaranteed prices and do not account for every farmer's grade, costs, debts, labour, or buyer relationship. No accuracy claim should be made until the system is evaluated on real, dated data over time. Local officer and farmer judgement remains essential.

## What To Do With an Alert
When CROPCAST shows MODERATE or HIGH glut risk, first check the data label, market, dates, Supply Index, forecast band, and recent modal prices. Then act early: talk to your FPO or officer, compare mandis after transport and commission costs, contact advance buyers or processors, consider grading and harvest stage, and avoid sending a whole large harvest to one crowded market without a plan. For future planting, consider staggered blocks. Do not abandon a crop, borrow heavily, or reject a reasonable buyer based solely on a forecast. If data is SAMPLE_DEMO, use the alert only to learn the system and verify real conditions locally.
