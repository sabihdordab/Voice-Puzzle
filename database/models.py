from sqlalchemy import create_engine, Column, Integer, String, Text, Enum
from sqlalchemy.ext.declarative import declarative_base
import enum, os

Base = declarative_base()

class PuzzleCategory(enum.Enum):
    MATH = "math"           
    TEXT = "text"          
    VISUAL = "visual"      
    MEMORY = "memory"       
    LOGIC = "logic"         
    SEQUENCE = "sequence"   

class PuzzleLanguage(enum.Enum):
    PERSIAN = "fa"
    ENGLISH = "en"

class Puzzle(Base):
    __tablename__ = 'puzzles'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    category = Column(Enum(PuzzleCategory), nullable=False)
    language = Column(Enum(PuzzleLanguage), nullable=False)
    text = Column(Text, nullable=False)  
    speech = Column(Text, nullable=True)
    answer = Column(String(500), nullable=False)  
    hint = Column(Text, nullable=True) 
    visual_data = Column(Text, nullable=True)  
    points = Column(Integer, default=10) 
    

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(BASE_DIR, "puzzles.db")
engine = create_engine(f"sqlite:///{db_path}")

def create_tables():
    Base.metadata.create_all(bind=engine)

if __name__ == "__main__":
    create_tables()
    print("Database and tables created successfully!")
