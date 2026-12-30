"""Deterministic SAMPLE/DEMO seed. Real district/mandi names + approximate city
coordinates; all prices/arrivals/production/weather are synthetic, labelled
source='SAMPLE_DEMO' everywhere. Replace via CSV import / Supabase later."""
import math, random, zlib
from datetime import date, timedelta
from sqlalchemy.orm import Session
from ..models.models import *
from ..security.auth import hash_password

DISTRICTS = [
    ("Telangana", "TS", [("Hyderabad",17.385,78.487),("Vikarabad",17.338,77.904),("Mahabubnagar",16.748,77.985),
                          ("Warangal",17.968,79.594),("Karimnagar",18.439,79.128),("Nalgonda",17.057,79.267)]),
    ("Andhra Pradesh", "AP", [("Anantapur",14.681,77.600),("Kurnool",15.828,78.037),("Chittoor",13.217,79.100),
                               ("Guntur",16.307,80.436),("Krishna",16.506,80.648),("YSR Kadapa",14.467,78.824)]),
]
# market, district, lat, lon, base modal price INR/quintal, base arrivals t/day, recent glut factor
MARKETS = [
    ("Bowenpally Market, Hyderabad","Hyderabad",17.472,78.487,1650,420,1.0),
    ("Vikarabad Mandi","Vikarabad",17.338,77.904,1350,260,1.9),
    ("Mahabubnagar Mandi","Mahabubnagar",16.748,77.985,1300,240,1.25),
    ("Warangal Mandi","Warangal",17.968,79.594,1400,300,0.95),
    ("Karimnagar Mandi","Karimnagar",18.439,79.128,1450,220,1.05),
    ("Anantapur Mandi","Anantapur",14.681,77.600,1250,380,1.35),
    ("Kurnool Mandi","Kurnool",15.828,78.037,1280,290,1.0),
    ("Madanapalle Market","Chittoor",13.551,78.502,1200,650,2.2),
    ("Guntur Mandi","Guntur",16.307,80.436,1500,310,0.9),
    ("Vijayawada Market","Krishna",16.506,80.648,1550,340,1.1),
    ("Nalgonda Mandi","Nalgonda",17.057,79.267,1380,210,1.0),
    ("Kadapa Mandi","YSR Kadapa",14.467,78.824,1320,260,1.15),
]
DEMO_USERS = [
    ("Demo Farmer","farmer@cropcast.demo","farmer123","farmer","Telangana","Vikarabad","approved"),
    ("Demo Officer","officer@cropcast.demo","officer123","officer","Telangana","Vikarabad","approved"),
    ("Demo Admin","admin@cropcast.demo","admin123","admin","Telangana","Hyderabad","approved"),
]

def seasonal(d: date) -> float:
    """Arrival seasonality: peaks late Feb-Mar and Oct-Nov (tomato harvest flushes)."""
    doy = d.timetuple().tm_yday
    return 1 + 0.55*math.exp(-((doy-70)/35)**2) + 0.45*math.exp(-((doy-305)/35)**2) - 0.25*math.exp(-((doy-190)/40)**2)

def seed(db: Session, days: int = 730) -> dict:
    # Already fully seeded (e.g. local SQLite or a previous Supabase run).
    if db.query(Market).count():
        return {"already_seeded": True}
    rng = random.Random(42)
    districts = {}
    for state_name, code, ds in DISTRICTS:
        # Reuse reference rows created by database/seed.sql in Supabase.
        st = db.query(State).filter_by(name=state_name).first()
        if st is None:
            st = State(name=state_name, code=code); db.add(st); db.flush()
        for name, lat, lon in ds:
            d = District(state_id=st.id, name=name, latitude=lat, longitude=lon); db.add(d); db.flush()
            districts[name] = d
            db.add(CropCalendar(district_id=d.id, sowing_start_month=10, sowing_end_month=12,
                                harvest_start_month=1, harvest_end_month=4))
            for yr in range(2019, 2026):
                area = rng.uniform(1800, 6500); y = rng.uniform(18, 30)
                db.add(ProductionHistory(state_id=st.id, district_id=d.id, year=yr, season="Rabi",
                                         cultivated_area_ha=round(area,1), production_t=round(area*y,1),
                                         yield_t_ha=round(y,2)))
    end = date.today(); start = end - timedelta(days=days-1)
    price_rows = arrival_rows = 0
    for mname, dname, lat, lon, base_price, base_arr, glut in MARKETS:
        m = Market(district_id=districts[dname].id, name=mname, latitude=lat, longitude=lon); db.add(m); db.flush()
        mrng = random.Random(zlib.crc32(mname.encode()))  # stable across runs
        for i in range(days):
            d = start + timedelta(days=i)
            seas = seasonal(d)
            recent = 1 + (glut-1) * min(1.0, max(0.0, (i-(days-45))/45))  # ramping glut episode
            arrivals = max(15.0, base_arr * seas * recent * mrng.uniform(0.78, 1.25))
            price = base_price * (1.55 - 0.55*seas*recent) * mrng.uniform(0.88, 1.14)
            price = min(max(price, 320), 4200)
            db.add(MandiArrival(market_id=m.id, record_date=d, arrival_quantity=round(arrivals,1)))
            db.add(MandiPrice(market_id=m.id, variety="Desi", record_date=d,
                              min_price=round(price*0.82), max_price=round(price*1.22), modal_price=round(price)))
            price_rows += 1; arrival_rows += 1
    # weather: weekly per district, 2 years
    wrng = random.Random(7); weather_rows = 0
    for d in districts.values():
        for i in range(0, days, 7):
            dt = start + timedelta(days=i)
            monsoon = 1 if dt.month in (6,7,8,9) else 0
            db.add(WeatherRecord(district_id=d.id, observation_date=dt,
                                 rainfall_mm=round(wrng.uniform(8,65) if monsoon else wrng.uniform(0,6),1),
                                 temperature_min=round(wrng.uniform(16,25),1), temperature_max=round(wrng.uniform(29,41),1),
                                 temperature_avg=round(wrng.uniform(24,33),1), humidity=round(wrng.uniform(45,88),1)))
            weather_rows += 1
    users = {}
    for name, email, pw, role, state, district, status in DEMO_USERS:
        u = User(full_name=name, email=email, phone="9000000000", password_hash=hash_password(pw), role=role,
                 state=state, district=district, village="Demo Village", verification_status=status,
                 designation="Agricultural Officer" if role=="officer" else None)
        db.add(u); db.flush(); users[role] = u
    # extra sample farmers for officer aggregates (labelled demo accounts, cannot log in usefully)
    extra = []
    for i, dname in enumerate(["Vikarabad","Madanapalle" if False else "Chittoor","Anantapur","Mahabubnagar","Warangal","Guntur"]*4):
        u = User(full_name=f"Sample Farmer {i+1}", email=f"sample{i+1}@cropcast.demo", phone="9000000001",
                 password_hash=hash_password("sample123"), role="farmer", district=dname,
                 state="Telangana" if dname in ("Vikarabad","Mahabubnagar","Warangal") else "Andhra Pradesh")
        db.add(u); db.flush(); extra.append((u, dname))
    today = date.today()
    def add_crop(farmer, district, area_acre, sow_offset, harvest_offset, variety="Arka Rakshak"):
        farm = Farm(farmer_id=farmer.id, name=f"{district} Farm", district=district,
                    state=farmer.state, village="Demo Village", land_area=area_acre+1, area_unit="acre",
                    irrigation_method="Drip", soil_type="Red soil")
        db.add(farm); db.flush()
        ha = area_acre * 0.404686; y = 24.0
        db.add(CropRegistration(farmer_id=farmer.id, farm_id=farm.id, variety=variety,
                                cultivated_area=area_acre, area_unit="acre", area_hectares=round(ha,3),
                                sowing_date=today-timedelta(days=sow_offset),
                                expected_harvest_date=today+timedelta(days=harvest_offset),
                                irrigation_type="Drip", estimated_yield_t_ha=y,
                                expected_production_t=round(ha*y,2)))
    add_crop(users["farmer"], "Vikarabad", 3.0, 62, 28)
    add_crop(users["farmer"], "Vikarabad", 1.5, 40, 50, "Pusa Ruby")
    for i, (u, dname) in enumerate(extra):
        add_crop(u, dname, round(rng.uniform(0.8, 5.0),1), rng.randint(35,85), rng.randint(5,60))
    db.commit()
    return {"states":2,"districts":len(districts),"markets":len(MARKETS),"price_rows":price_rows,
            "arrival_rows":arrival_rows,"weather_rows":weather_rows,"demo_users":len(DEMO_USERS),
            "sample_farmers":len(extra),"date_range":[str(start),str(end)],"source":"SAMPLE_DEMO"}
