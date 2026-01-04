from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn

from core.config import settings
from core.eureka_client import register_with_eureka, deregister_from_eureka
from api.routes import auth, users, health
from database.session import create_tables

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    create_tables()
    if settings.EUREKA_ENABLED:
        register_with_eureka()
    yield
    # Shutdown
    if settings.EUREKA_ENABLED:
        deregister_from_eureka()

app = FastAPI(
    title="E-commerce User Service",
    description="User management for e-commerce platform",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, tags=["Health"])
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])

@app.get("/")
async def root():
    return {
        "service": "E-commerce User Service",
        "version": "1.0.0",
        "database": "PostgreSQL",
        "docs": "/docs"
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=True
    )
