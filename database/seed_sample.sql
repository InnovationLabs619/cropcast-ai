-- CROPCAST AI labelled SAMPLE_DEMO seed for Supabase.
-- Synthetic prices/arrivals/production/weather; real district/mandi names.
-- Replace with real AGMARKNET/DES/IMD imports before claiming live forecasts.
insert into states (name, code) values ('Telangana','TS'),('Andhra Pradesh','AP')
on conflict (name) do nothing;

insert into districts (state_id, name, latitude, longitude)
select s.id, v.name, v.lat, v.lon from (values
 ('Telangana','Hyderabad',17.385,78.487),('Telangana','Vikarabad',17.338,77.904),
 ('Telangana','Mahabubnagar',16.748,77.985),('Telangana','Warangal',17.968,79.594),
 ('Telangana','Karimnagar',18.439,79.128),('Telangana','Nalgonda',17.057,79.267),
 ('Andhra Pradesh','Anantapur',14.681,77.600),('Andhra Pradesh','Kurnool',15.828,78.037),
 ('Andhra Pradesh','Chittoor',13.217,79.100),('Andhra Pradesh','Guntur',16.307,80.436),
 ('Andhra Pradesh','Krishna',16.506,80.648),('Andhra Pradesh','YSR Kadapa',14.467,78.824)
) v(state,name,lat,lon) join states s on s.name=v.state
on conflict (state_id,name) do nothing;

insert into markets (district_id, name, latitude, longitude, source)
select d.id, v.name, v.lat, v.lon, 'SAMPLE_DEMO' from (values
 ('Bowenpally Market, Hyderabad','Hyderabad',17.472,78.487),
 ('Vikarabad Mandi','Vikarabad',17.338,77.904),
 ('Mahabubnagar Mandi','Mahabubnagar',16.748,77.985),
 ('Warangal Mandi','Warangal',17.968,79.594),
 ('Karimnagar Mandi','Karimnagar',18.439,79.128),
 ('Anantapur Mandi','Anantapur',14.681,77.600),
 ('Kurnool Mandi','Kurnool',15.828,78.037),
 ('Madanapalle Market','Chittoor',13.551,78.502),
 ('Guntur Mandi','Guntur',16.307,80.436),
 ('Vijayawada Market','Krishna',16.506,80.648),
 ('Nalgonda Mandi','Nalgonda',17.057,79.267),
 ('Kadapa Mandi','YSR Kadapa',14.467,78.824)
) v(name,district,lat,lon) join districts d on d.name=v.district
where not exists (select 1 from markets m where m.name=v.name);

-- 730 days of synthetic arrivals + prices per market, with recent glut ramps
-- for Vikarabad (1.9x) and Madanapalle/Chittoor (2.2x), matching backend seed.
with base as (
 select m.id, m.name,
  case m.name when 'Bowenpally Market, Hyderabad' then 1650 when 'Vikarabad Mandi' then 1350
   when 'Mahabubnagar Mandi' then 1300 when 'Warangal Mandi' then 1400 when 'Karimnagar Mandi' then 1450
   when 'Anantapur Mandi' then 1250 when 'Kurnool Mandi' then 1280 when 'Madanapalle Market' then 1200
   when 'Guntur Mandi' then 1500 when 'Vijayawada Market' then 1550 when 'Nalgonda Mandi' then 1380
   else 1320 end as base_price,
  case m.name when 'Bowenpally Market, Hyderabad' then 420 when 'Vikarabad Mandi' then 260
   when 'Mahabubnagar Mandi' then 240 when 'Warangal Mandi' then 300 when 'Karimnagar Mandi' then 220
   when 'Anantapur Mandi' then 380 when 'Kurnool Mandi' then 290 when 'Madanapalle Market' then 650
   when 'Guntur Mandi' then 310 when 'Vijayawada Market' then 340 when 'Nalgonda Mandi' then 210
   else 260 end as base_arr,
  case m.name when 'Vikarabad Mandi' then 1.9 when 'Madanapalle Market' then 2.2
   when 'Anantapur Mandi' then 1.35 when 'Mahabubnagar Mandi' then 1.25 else 1.0 end as glut
 from markets m
), days as (
 select b.*, d::date as dt,
  extract(doy from d)::float as doy,
  (d::date-(current_date-729))::float as i
 from base b cross join generate_series(current_date-729, current_date, interval '1 day') d
), calc as (
 select *,
  1+0.55*exp(-power((doy-70)/35,2))+0.45*exp(-power((doy-305)/35,2))-0.25*exp(-power((doy-190)/40,2)) as seas,
  1+(glut-1)*least(1,greatest(0,(i-685)/45)) as recent,
  (abs(hashtext(name||dt::text))%1000)/1000.0 as r1,
  (abs(hashtext(dt::text||name))%1000)/1000.0 as r2
 from days
)
insert into mandi_arrivals (market_id, commodity, record_date, arrival_quantity, arrival_unit, source)
select id,'Tomato',dt,round(greatest(15,base_arr*seas*recent*(0.78+0.47*r1))::numeric,1),'tonnes','SAMPLE_DEMO'
from calc on conflict (market_id,commodity,record_date,source) do nothing;

with base as (
 select m.id, m.name,
  case m.name when 'Bowenpally Market, Hyderabad' then 1650 when 'Vikarabad Mandi' then 1350
   when 'Mahabubnagar Mandi' then 1300 when 'Warangal Mandi' then 1400 when 'Karimnagar Mandi' then 1450
   when 'Anantapur Mandi' then 1250 when 'Kurnool Mandi' then 1280 when 'Madanapalle Market' then 1200
   when 'Guntur Mandi' then 1500 when 'Vijayawada Market' then 1550 when 'Nalgonda Mandi' then 1380
   else 1320 end as base_price,
  case m.name when 'Vikarabad Mandi' then 1.9 when 'Madanapalle Market' then 2.2
   when 'Anantapur Mandi' then 1.35 when 'Mahabubnagar Mandi' then 1.25 else 1.0 end as glut
 from markets m
), days as (
 select b.*, d::date as dt, extract(doy from d)::float as doy,
  (d::date-(current_date-729))::float as i
 from base b cross join generate_series(current_date-729, current_date, interval '1 day') d
), calc as (
 select *,
  1+0.55*exp(-power((doy-70)/35,2))+0.45*exp(-power((doy-305)/35,2))-0.25*exp(-power((doy-190)/40,2)) as seas,
  1+(glut-1)*least(1,greatest(0,(i-685)/45)) as recent,
  (abs(hashtext(dt::text||name))%1000)/1000.0 as r2
 from days
), priced as (
 select *, least(4200,greatest(320,base_price*(1.55-0.55*seas*recent)*(0.88+0.26*r2))) as price from calc
)
insert into mandi_prices (market_id, commodity, variety, record_date, min_price, max_price, modal_price, price_unit, source)
select id,'Tomato','Desi',dt,round(price*0.82),round(price*1.22),round(price),'INR/quintal','SAMPLE_DEMO'
from priced on conflict (market_id,commodity,record_date,source) do nothing;

insert into crop_calendars (district_id,crop,sowing_start_month,sowing_end_month,harvest_start_month,harvest_end_month,source)
select id,'Tomato',10,12,1,4,'SAMPLE_DEMO' from districts d
where not exists (select 1 from crop_calendars c where c.district_id=d.id);

insert into production_history (state_id,district_id,crop,year,season,cultivated_area_ha,production_t,yield_t_ha,source)
select d.state_id,d.id,'Tomato',y,'Rabi',
 round((1800+(abs(hashtext(d.name||y::text))%4700))::numeric,1),
 round(((1800+(abs(hashtext(d.name||y::text))%4700))*(18+(abs(hashtext(y::text||d.name))%1200)/100.0))::numeric,1),
 round((18+(abs(hashtext(y::text||d.name))%1200)/100.0)::numeric,2),'SAMPLE_DEMO'
from districts d cross join generate_series(2019,2025) y
where not exists (select 1 from production_history p where p.district_id=d.id and p.year=y);

insert into weather_records (district_id,observation_date,rainfall_mm,temperature_min,temperature_max,temperature_avg,humidity,source)
select d.id,dt::date,
 round((case when extract(month from dt) in (6,7,8,9) then 8+(abs(hashtext(d.name||dt::text))%5700)/100.0
        else (abs(hashtext(d.name||dt::text))%600)/100.0 end)::numeric,1),
 round((16+(abs(hashtext(dt::text||d.name))%900)/100.0)::numeric,1),
 round((29+(abs(hashtext(d.name||'x'||dt::text))%1200)/100.0)::numeric,1),
 round((24+(abs(hashtext(d.name||'y'||dt::text))%900)/100.0)::numeric,1),
 round((45+(abs(hashtext(d.name||'z'||dt::text))%4300)/100.0)::numeric,1),'SAMPLE_DEMO'
from districts d cross join generate_series(current_date-728,current_date,interval '7 days') dt
where not exists (select 1 from weather_records w where w.district_id=d.id and w.observation_date=dt::date);

insert into user_profiles (full_name,email,phone,password_hash,role,state,district,village,verification_status,designation) values
('Demo Farmer','farmer@cropcast.demo','9000000000','pbkdf2$5d523404246ee9506e3aa2c4d639902a$3b4e945a6084001c2842173cd710e6502c32bf2a01b5cc2e52d3b7a21fc70dce','farmer','Telangana','Vikarabad','Demo Village','approved',null),
('Demo Officer','officer@cropcast.demo','9000000000','pbkdf2$ee6c3b51090fdb417e538c85f189069c$9d808dec5ec8a20048b24dab8c5b2fc605b3914cb7e2843e3f412f6bdc085d67','officer','Telangana','Vikarabad','Demo Village','approved','Agricultural Officer'),
('Demo Admin','admin@cropcast.demo','9000000000','pbkdf2$7968f30628ed77fbb6f681972c8191a7$0aee9d73573b573bccc9e0c906f28df1b1fc39e9cbb56b923da3dcb2727ab9c7','admin','Telangana','Hyderabad','Demo Village','approved',null)
on conflict (email) do nothing;

insert into user_profiles (full_name,email,phone,password_hash,role,state,district,village,verification_status)
select 'Sample Farmer '||i,'sample'||i||'@cropcast.demo','9000000001',
 'pbkdf2$d685c671d18e0c8cecc728f171cc128b$3a7be8668c05b0190a0ce4c7c475deac6ae78ff2bad91bd9f78a96e450b5aa96',
 'farmer',case when d in ('Vikarabad','Mahabubnagar','Warangal') then 'Telangana' else 'Andhra Pradesh' end,
 d,'Demo Village','approved'
from (select i,(array['Vikarabad','Chittoor','Anantapur','Mahabubnagar','Warangal','Guntur'])[1+(i-1)%6] as d
      from generate_series(1,24) i) s
on conflict (email) do nothing;

insert into farms (farmer_id,name,state,district,village,land_area,area_unit,irrigation_method,soil_type)
select u.id,u.district||' Farm',u.state,u.district,'Demo Village',4,'acre','Drip','Red soil'
from user_profiles u where u.email like '%@cropcast.demo' and u.role='farmer'
and not exists (select 1 from farms f where f.farmer_id=u.id);

insert into crop_registrations (farmer_id,farm_id,crop_name,variety,cultivated_area,area_unit,area_hectares,
 sowing_date,expected_harvest_date,irrigation_type,estimated_yield_t_ha,expected_production_t,verification_status)
select f.farmer_id,f.id,'Tomato','Arka Rakshak',3,'acre',1.214,current_date-62,current_date+28,'Drip',24,29.14,'self_reported'
from farms f join user_profiles u on u.id=f.farmer_id
where not exists (select 1 from crop_registrations c where c.farm_id=f.id);

select (select count(*) from districts) as districts,(select count(*) from markets) as markets,
 (select count(*) from mandi_prices) as prices,(select count(*) from mandi_arrivals) as arrivals,
 (select count(*) from user_profiles) as users,(select count(*) from crop_registrations) as crops;
