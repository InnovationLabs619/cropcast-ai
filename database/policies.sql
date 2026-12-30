-- Supabase Row Level Security. Assumes user_profiles.id = auth.uid() mapping is
-- adapted (uuid) when Supabase Auth is enabled; role read from user_profiles.
-- Until then the FastAPI backend enforces the same rules server-side.
alter table farms enable row level security;
alter table crop_registrations enable row level security;
alter table user_profiles enable row level security;
alter table notifications enable row level security;
alter table mandi_prices enable row level security;
alter table mandi_arrivals enable row level security;
alter table risk_alerts enable row level security;
-- Farmers manage only their own farms/crops; officers/admins read aggregates via backend.
create policy farms_owner on farms for all using (farmer_id::text = auth.uid()::text)
  with check (farmer_id::text = auth.uid()::text);
create policy crops_owner on crop_registrations for all using (farmer_id::text = auth.uid()::text)
  with check (farmer_id::text = auth.uid()::text);
create policy profile_self on user_profiles for select using (id::text = auth.uid()::text);
create policy notifications_owner on notifications for select using (user_id::text = auth.uid()::text);
-- Market/risk data is public read (no farmer PII); writes only via service role / backend.
create policy prices_public_read on mandi_prices for select using (true);
create policy arrivals_public_read on mandi_arrivals for select using (true);
create policy risk_public_read on risk_alerts for select using (true);
