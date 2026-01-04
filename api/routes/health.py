from fastapi import APIRouter
from datetime import datetime
import psycopg2
from core.config import settings

router = APIRouter()

@router.get("/health")
async def health_check():
    # Check database connection
    db_status = "UP"
    try:
        conn = psycopg2.connect(settings.DATABASE_URL)
        conn.close()
    except Exception as e:
        db_status = f"DOWN: {str(e)}"

    return {
        "status": "UP",
        "service": "ecommerce-user-service",
        "database": db_status,
        "timestamp": datetime.now().isoformat()
    }
