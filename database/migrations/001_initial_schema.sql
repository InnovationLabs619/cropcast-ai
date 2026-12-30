-- CROPCAST AI — Supabase PostgreSQL schema (mirrors backend SQLAlchemy models).
-- Run in Supabase SQL editor, then policies.sql, then seed.sql.
create table if not exists states (id bigint generated always as identity primary key, name text unique not null, code text unique);
create table if not exists districts (id bigint generated always as identity primary key,
  state_id bigint not null references states(id), name text not null, latitude double precision, longitude double precision,
  unique(state_id, name));
create table if not exists markets (id bigint generated always as identity primary key,
  district_id bigint not null references districts(id), name text not null,
  latitude double precision, longitude double precision, source text default 'SAMPLE_DEMO');
-- user_profiles.id references auth.users(id) in Supabase; kept bigint here for local parity.
create table if not exists user_profiles (id bigint generated always as identity primary key,
  full_name text not null, email text unique not null, phone text, password_hash text,
  role text not null default 'farmer' check (role in ('farmer','officer','admin')),
  state text, district text, village text, preferred_language text default 'en', designation text,
  verification_status text default 'approved', is_active boolean default true, created_at timestamptz default now());
create table if not exists farms (id bigint generated always as identity primary key,
  farmer_id bigint not null references user_profiles(id), name text not null, state text, district text, village text,
  land_area double precision, area_unit text default 'acre', latitude double precision, longitude double precision,
  irrigation_method text, soil_type text, created_at timestamptz default now());
create table if not exists crop_registrations (id bigint generated always as identity primary key,
  farmer_id bigint not null references user_profiles(id), farm_id bigint not null references farms(id),
  crop_name text default 'Tomato', variety text, cultivated_area double precision not null, area_unit text default 'acre',
  area_hectares double precision, sowing_date date, expected_harvest_date date, irrigation_type text,
  estimated_yield_t_ha double precision, expected_production_t double precision,
  verification_status text default 'self_reported', created_at timestamptz default now(), updated_at timestamptz default now());
create table if not exists mandi_prices (id bigint generated always as identity primary key,
  market_id bigint not null references markets(id), commodity text default 'Tomato', variety text,
  record_date date not null, min_price double precision, max_price double precision, modal_price double precision not null,
  price_unit text default 'INR/quintal', source text default 'SAMPLE_DEMO', imported_at timestamptz default now(),
  unique(market_id, commodity, record_date, source));
create table if not exists mandi_arrivals (id bigint generated always as identity primary key,
  market_id bigint not null references markets(id), commodity text default 'Tomato', record_date date not null,
  arrival_quantity double precision not null, arrival_unit text default 'tonnes', source text default 'SAMPLE_DEMO',
  unique(market_id, commodity, record_date, source));
create table if not exists production_history (id bigint generated always as identity primary key,
  state_id bigint references states(id), district_id bigint references districts(id), crop text default 'Tomato',
  year int, season text, cultivated_area_ha double precision, production_t double precision,
  yield_t_ha double precision, source text default 'SAMPLE_DEMO');
create table if not exists weather_records (id bigint generated always as identity primary key,
  district_id bigint references districts(id), observation_date date, rainfall_mm double precision,
  temperature_min double precision, temperature_max double precision, temperature_avg double precision,
  humidity double precision, source text default 'SAMPLE_DEMO');
create table if not exists crop_calendars (id bigint generated always as identity primary key,
  district_id bigint references districts(id), crop text default 'Tomato',
  sowing_start_month int, sowing_end_month int, harvest_start_month int, harvest_end_month int, source text default 'SAMPLE_DEMO');
create table if not exists predictions (id bigint generated always as identity primary key,
  state_id bigint, district_id bigint, market_id bigint, crop text default 'Tomato', prediction_type text,
  forecast_generated_at timestamptz default now(), target_period_start date, target_period_end date,
  predicted_value double precision, lower_bound double precision, upper_bound double precision, unit text,
  model_version text, interval_type text, data_coverage text, created_at timestamptz default now());
create table if not exists model_runs (id bigint generated always as identity primary key,
  model_name text, model_version text, algorithm text, trained_at timestamptz default now(),
  dataset_version text, features text, metrics_json text, test_period text, is_active boolean default false, status text default 'completed');
create table if not exists risk_alerts (id bigint generated always as identity primary key,
  district_id bigint references districts(id), crop text default 'Tomato', risk_level text,
  supply_index double precision, predicted_price_change_pct double precision, alert_reason text,
  supporting_metrics text, forecast_period text, status text default 'active', created_at timestamptz default now());
create table if not exists notifications (id bigint generated always as identity primary key,
  user_id bigint references user_profiles(id), title text, message_en text, message_te text,
  channel text default 'in_app', status text default 'unread', created_at timestamptz default now());
create table if not exists data_imports (id bigint generated always as identity primary key,
  source text, dataset_type text, filename text, rows_total int, rows_imported int, rows_rejected int,
  rows_duplicate int, errors_json text, imported_by bigint, created_at timestamptz default now());
create table if not exists audit_logs (id bigint generated always as identity primary key,
  actor_id bigint, action text, details text, created_at timestamptz default now());
create index if not exists idx_prices_market_date on mandi_prices(market_id, record_date);
create index if not exists idx_arrivals_market_date on mandi_arrivals(market_id, record_date);
create index if not exists idx_crops_farmer on crop_registrations(farmer_id);
create index if not exists idx_crops_harvest on crop_registrations(expected_harvest_date);
create index if not exists idx_weather_district_date on weather_records(district_id, observation_date);
