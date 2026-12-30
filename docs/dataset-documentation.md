# Datasets
Seed (SAMPLE_DEMO, deterministic RNG): 2 states, 12 districts, 12 mandis (real names, approx.
city coordinates), 730 days × 12 markets of synthetic tomato modal/min/max prices (INR/quintal)
and arrivals (tonnes/day) with harvest-flush seasonality and ramping glut episodes in
Madanapalle/Vikarabad/Anantapur; production history 2019–2025 per district; weekly weather;
demo + sample farmer registrations. Source column = SAMPLE_DEMO on every seeded row.
Real sources (credential/CSV): AGMARKNET daily prices/arrivals, DES area/production/yield,
IMD rainfall/temperature, eNAM supplementary, first-party farmer registrations.
CSV schemas + templates: ml/datasets/sample/. Units normalized on import (INR/kg→quintal,
quintals→tonnes, acre→hectare). Invalid rows reported per-row, duplicates detected on
(market, date, source).
