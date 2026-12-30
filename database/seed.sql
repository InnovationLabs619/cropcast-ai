-- Reference data only (states/districts/markets). Time-series demo data is seeded
-- by the backend (source='SAMPLE_DEMO'); real data arrives via CSV import.
insert into states (name, code) values ('Telangana','TS'), ('Andhra Pradesh','AP') on conflict (name) do nothing;
-- Districts/markets: see backend/app/services/seed.py DISTRICTS/MARKETS for the canonical list
-- (12 districts, 12 mandis with approximate city coordinates, labelled SAMPLE_DEMO).
