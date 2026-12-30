from sqlalchemy import Column, Integer, String, Float, Date, DateTime, ForeignKey, Boolean, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from ..database.db import Base

def now(): return datetime.now(timezone.utc)

class State(Base):
    __tablename__ = "states"
    id = Column(Integer, primary_key=True); name = Column(String, unique=True, nullable=False); code = Column(String, unique=True)

class District(Base):
    __tablename__ = "districts"
    id = Column(Integer, primary_key=True); state_id = Column(Integer, ForeignKey("states.id"), nullable=False)
    name = Column(String, nullable=False); latitude = Column(Float); longitude = Column(Float)
    __table_args__ = (UniqueConstraint("state_id", "name"),)
    state = relationship("State")

class Market(Base):
    __tablename__ = "markets"
    id = Column(Integer, primary_key=True); district_id = Column(Integer, ForeignKey("districts.id"), nullable=False)
    name = Column(String, nullable=False); latitude = Column(Float); longitude = Column(Float); source = Column(String, default="SAMPLE_DEMO")
    district = relationship("District")

class User(Base):
    __tablename__ = "user_profiles"
    id = Column(Integer, primary_key=True); full_name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False); phone = Column(String)
    password_hash = Column(String, nullable=False); role = Column(String, nullable=False, default="farmer")
    state = Column(String); district = Column(String); village = Column(String)
    preferred_language = Column(String, default="en"); designation = Column(String)
    verification_status = Column(String, default="approved")  # officers start 'pending'
    is_active = Column(Boolean, default=True); created_at = Column(DateTime, default=now)

class Farm(Base):
    __tablename__ = "farms"
    id = Column(Integer, primary_key=True); farmer_id = Column(Integer, ForeignKey("user_profiles.id"), nullable=False)
    name = Column(String, nullable=False); state = Column(String); district = Column(String); village = Column(String)
    land_area = Column(Float); area_unit = Column(String, default="acre")
    latitude = Column(Float); longitude = Column(Float); irrigation_method = Column(String); soil_type = Column(String)
    created_at = Column(DateTime, default=now)

class CropRegistration(Base):
    __tablename__ = "crop_registrations"
    id = Column(Integer, primary_key=True); farmer_id = Column(Integer, ForeignKey("user_profiles.id"), nullable=False)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    crop_name = Column(String, default="Tomato"); variety = Column(String)
    cultivated_area = Column(Float, nullable=False); area_unit = Column(String, default="acre")
    area_hectares = Column(Float); sowing_date = Column(Date); expected_harvest_date = Column(Date)
    irrigation_type = Column(String); estimated_yield_t_ha = Column(Float); expected_production_t = Column(Float)
    verification_status = Column(String, default="self_reported")
    created_at = Column(DateTime, default=now); updated_at = Column(DateTime, default=now, onupdate=now)
    farm = relationship("Farm")

class MandiPrice(Base):
    __tablename__ = "mandi_prices"
    id = Column(Integer, primary_key=True); market_id = Column(Integer, ForeignKey("markets.id"), nullable=False)
    commodity = Column(String, default="Tomato"); variety = Column(String); record_date = Column(Date, nullable=False, index=True)
    min_price = Column(Float); max_price = Column(Float); modal_price = Column(Float, nullable=False)
    price_unit = Column(String, default="INR/quintal"); source = Column(String, default="SAMPLE_DEMO"); imported_at = Column(DateTime, default=now)
    __table_args__ = (UniqueConstraint("market_id", "commodity", "record_date", "source"),)
    market = relationship("Market")

class MandiArrival(Base):
    __tablename__ = "mandi_arrivals"
    id = Column(Integer, primary_key=True); market_id = Column(Integer, ForeignKey("markets.id"), nullable=False)
    commodity = Column(String, default="Tomato"); record_date = Column(Date, nullable=False, index=True)
    arrival_quantity = Column(Float, nullable=False); arrival_unit = Column(String, default="tonnes"); source = Column(String, default="SAMPLE_DEMO")
    __table_args__ = (UniqueConstraint("market_id", "commodity", "record_date", "source"),)
    market = relationship("Market")

class ProductionHistory(Base):
    __tablename__ = "production_history"
    id = Column(Integer, primary_key=True); state_id = Column(Integer, ForeignKey("states.id")); district_id = Column(Integer, ForeignKey("districts.id"))
    crop = Column(String, default="Tomato"); year = Column(Integer); season = Column(String)
    cultivated_area_ha = Column(Float); production_t = Column(Float); yield_t_ha = Column(Float); source = Column(String, default="SAMPLE_DEMO")
    district = relationship("District")

class WeatherRecord(Base):
    __tablename__ = "weather_records"
    id = Column(Integer, primary_key=True); district_id = Column(Integer, ForeignKey("districts.id"))
    observation_date = Column(Date, index=True); rainfall_mm = Column(Float)
    temperature_min = Column(Float); temperature_max = Column(Float); temperature_avg = Column(Float); humidity = Column(Float)
    source = Column(String, default="SAMPLE_DEMO")

class CropCalendar(Base):
    __tablename__ = "crop_calendars"
    id = Column(Integer, primary_key=True); district_id = Column(Integer, ForeignKey("districts.id")); crop = Column(String, default="Tomato")
    sowing_start_month = Column(Integer); sowing_end_month = Column(Integer); harvest_start_month = Column(Integer); harvest_end_month = Column(Integer)
    source = Column(String, default="SAMPLE_DEMO")

class Prediction(Base):
    __tablename__ = "predictions"
    id = Column(Integer, primary_key=True); state_id = Column(Integer); district_id = Column(Integer); market_id = Column(Integer)
    crop = Column(String, default="Tomato"); prediction_type = Column(String)
    forecast_generated_at = Column(DateTime, default=now); target_period_start = Column(Date); target_period_end = Column(Date)
    predicted_value = Column(Float); lower_bound = Column(Float); upper_bound = Column(Float); unit = Column(String)
    model_version = Column(String); interval_type = Column(String); data_coverage = Column(String); created_at = Column(DateTime, default=now)

class ModelRun(Base):
    __tablename__ = "model_runs"
    id = Column(Integer, primary_key=True); model_name = Column(String); model_version = Column(String)
    algorithm = Column(String); trained_at = Column(DateTime, default=now); dataset_version = Column(String)
    features = Column(Text); metrics_json = Column(Text); test_period = Column(String); is_active = Column(Boolean, default=False); status = Column(String, default="completed")

class RiskAlert(Base):
    __tablename__ = "risk_alerts"
    id = Column(Integer, primary_key=True); district_id = Column(Integer, ForeignKey("districts.id")); crop = Column(String, default="Tomato")
    risk_level = Column(String); supply_index = Column(Float); predicted_price_change_pct = Column(Float)
    alert_reason = Column(Text); supporting_metrics = Column(Text); forecast_period = Column(String)
    status = Column(String, default="active"); created_at = Column(DateTime, default=now)
    district = relationship("District")

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True); user_id = Column(Integer, ForeignKey("user_profiles.id"))
    title = Column(String); message_en = Column(Text); message_te = Column(Text)
    channel = Column(String, default="in_app"); status = Column(String, default="unread"); created_at = Column(DateTime, default=now)

class DataImport(Base):
    __tablename__ = "data_imports"
    id = Column(Integer, primary_key=True); source = Column(String); dataset_type = Column(String); filename = Column(String)
    rows_total = Column(Integer); rows_imported = Column(Integer); rows_rejected = Column(Integer); rows_duplicate = Column(Integer)
    errors_json = Column(Text); imported_by = Column(Integer); created_at = Column(DateTime, default=now)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True); actor_id = Column(Integer); action = Column(String); details = Column(Text); created_at = Column(DateTime, default=now)
