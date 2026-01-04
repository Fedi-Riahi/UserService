from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Service
    SERVICE_NAME: str = "user-service"
    PORT: int = 5003

    # Eureka
    EUREKA_SERVER: str = "http://localhost:8761/eureka"
    EUREKA_ENABLED: bool = True

    # PostgreSQL Database
    DATABASE_URL: str = "postgresql://postgres:postgres123@localhost:5432/ecommerce_users"

    # JWT
    SECRET_KEY: str = "your-ecommerce-secret-key-change-this"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # CORS
    ALLOWED_ORIGINS: list = ["http://localhost:3000", "http://localhost:8080"]

    class Config:
        env_file = ".env"

settings = Settings()
