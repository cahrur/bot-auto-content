"""AppSetting model — key-value store for app configuration."""

from sqlalchemy import Column, Integer, String, Text, DateTime, func

from app.database import Base


class AppSetting(Base):
    __tablename__ = "app_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=True)
    label = Column(String(200), nullable=True)
    group = Column(String(50), nullable=False, default="general")
    is_secret = Column(Integer, default=0)  # 1 = mask in response
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
