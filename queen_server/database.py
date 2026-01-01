from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

DATABASE_URL = "sqlite:///./queen.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Worker(Base):
    __tablename__ = "workers"
    
    id = Column(String, primary_key=True, index=True)
    reputation = Column(Float, default=10.0)
    balance = Column(Integer, default=0)
    joined_at = Column(DateTime, default=datetime.utcnow)

class TaskLog(Base):
    __tablename__ = "task_logs"
    
    task_id = Column(String, primary_key=True, index=True)
    worker_id = Column(String, index=True)
    status = Column(String)
    reward = Column(Integer)
    completed_at = Column(DateTime, default=datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Helper Methods ---
def register_worker_if_new(db, worker_id: str):
    worker = db.query(Worker).filter(Worker.id == worker_id).first()
    if not worker:
        new_worker = Worker(id=worker_id)
        db.add(new_worker)
        db.commit()
        db.refresh(new_worker)
        print(f"[*] New Worker Registered: {worker_id}")
    return worker

def process_reward(db, worker_id: str, task_id: str, status: str):
    reward = 0
    if status == "SUCCESS":
        reward = 10  # Flat reward for MVP
    
    # Update Worker
    worker = db.query(Worker).filter(Worker.id == worker_id).first()
    if worker and status == "SUCCESS":
        worker.balance += reward
        worker.reputation += 0.1
    
    # Log Task
    log = TaskLog(task_id=task_id, worker_id=worker_id, status=status, reward=reward)
    db.add(log)
    db.commit()
    return reward

def slash_worker(db, worker_id: str, task_id: str):
    worker = db.query(Worker).filter(Worker.id == worker_id).first()
    if worker:
        # Penalize heavily
        worker.reputation = max(0, worker.reputation - 5.0)
    
    log = TaskLog(task_id=task_id, worker_id=worker_id, status="SLASHED", reward=0)
    db.add(log)
    db.commit()
    print(f"!!! SLASHED Worker {worker_id} for Task {task_id} !!!")
