from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DB_URL = "mysql+pymysql://Ntdung:123456@localhost:3306/ecommerce_db"

engine = create_engine(DB_URL)

LocalSession = sessionmaker(autoflush=False, autocommit=False, bind=engine)

Base = declarative_base()