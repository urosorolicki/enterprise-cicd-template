"""
Application configuration using Pydantic settings
"""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings with validation"""
    
    # Application
    app_name: str = Field(default="Enterprise Python API", description="Application name")
    environment: str = Field(default="development", description="Environment (development, staging, production)")
    debug: bool = Field(default=False, description="Debug mode")
    log_level: str = Field(default="INFO", description="Log level")
    
    # Server
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    workers: int = Field(default=1, description="Number of worker processes")
    
    # Security
    secret_key: str = Field(default="your-secret-key-change-in-production", description="Secret key for JWT")
    access_token_expire_minutes: int = Field(default=30, description="Access token expiration in minutes")
    algorithm: str = Field(default="HS256", description="JWT algorithm")
    
    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080"],
        description="Allowed CORS origins"
    )
    
    # Allowed hosts
    allowed_hosts: Optional[List[str]] = Field(
        default=None,
        description="Allowed hosts for TrustedHostMiddleware"
    )
    
    # Database
    database_url: Optional[str] = Field(
        default=None,
        description="Database URL (PostgreSQL)"
    )
    database_pool_size: int = Field(default=5, description="Database connection pool size")
    database_max_overflow: int = Field(default=10, description="Database max overflow connections")
    
    # Redis
    redis_url: Optional[str] = Field(
        default=None,
        description="Redis URL for caching and sessions"
    )
    redis_password: Optional[str] = Field(default=None, description="Redis password")
    redis_db: int = Field(default=0, description="Redis database number")
    
    # Celery (for async tasks)
    celery_broker_url: Optional[str] = Field(
        default=None,
        description="Celery broker URL"
    )
    celery_result_backend: Optional[str] = Field(
        default=None,
        description="Celery result backend URL"
    )
    
    # External services
    external_api_url: Optional[str] = Field(
        default=None,
        description="External API URL"
    )
    external_api_key: Optional[str] = Field(
        default=None,
        description="External API key"
    )
    
    # Monitoring
    enable_metrics: bool = Field(default=True, description="Enable Prometheus metrics")
    metrics_path: str = Field(default="/metrics", description="Metrics endpoint path")
    
    # Feature flags
    enable_swagger: bool = Field(default=True, description="Enable Swagger documentation")
    enable_user_registration: bool = Field(default=True, description="Enable user registration")
    enable_rate_limiting: bool = Field(default=True, description="Enable rate limiting")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        
        # Environment variable mapping
        fields = {
            "app_name": {"env": "APP_NAME"},
            "environment": {"env": "ENVIRONMENT"},
            "debug": {"env": "DEBUG"},
            "log_level": {"env": "LOG_LEVEL"},
            "host": {"env": "HOST"},
            "port": {"env": "PORT"},
            "workers": {"env": "WORKERS"},
            "secret_key": {"env": "SECRET_KEY"},
            "access_token_expire_minutes": {"env": "ACCESS_TOKEN_EXPIRE_MINUTES"},
            "algorithm": {"env": "ALGORITHM"},
            "cors_origins": {"env": "CORS_ORIGINS"},
            "allowed_hosts": {"env": "ALLOWED_HOSTS"},
            "database_url": {"env": "DATABASE_URL"},
            "database_pool_size": {"env": "DATABASE_POOL_SIZE"},
            "database_max_overflow": {"env": "DATABASE_MAX_OVERFLOW"},
            "redis_url": {"env": "REDIS_URL"},
            "redis_password": {"env": "REDIS_PASSWORD"},
            "redis_db": {"env": "REDIS_DB"},
            "celery_broker_url": {"env": "CELERY_BROKER_URL"},
            "celery_result_backend": {"env": "CELERY_RESULT_BACKEND"},
            "external_api_url": {"env": "EXTERNAL_API_URL"},
            "external_api_key": {"env": "EXTERNAL_API_KEY"},
            "enable_metrics": {"env": "ENABLE_METRICS"},
            "metrics_path": {"env": "METRICS_PATH"},
            "enable_swagger": {"env": "ENABLE_SWAGGER"},
            "enable_user_registration": {"env": "ENABLE_USER_REGISTRATION"},
            "enable_rate_limiting": {"env": "ENABLE_RATE_LIMITING"},
        }
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Set environment-specific defaults
        if self.environment == "production":
            self.debug = False
            self.enable_swagger = False
            self.log_level = "INFO"
        elif self.environment == "development":
            self.debug = True
            self.enable_swagger = True
            self.log_level = "DEBUG"
    
    @property
    def is_production(self) -> bool:
        """Check if running in production"""
        return self.environment == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development"""
        return self.environment == "development"
    
    @property
    def is_testing(self) -> bool:
        """Check if running in testing"""
        return self.environment == "testing"


# Create settings instance
settings = Settings()

# Validation for required settings in production
if settings.is_production:
    required_settings = [
        "secret_key",
        "database_url",
        "redis_url"
    ]
    
    missing_settings = []
    for setting in required_settings:
        value = getattr(settings, setting)
        if not value or (isinstance(value, str) and value in ["your-secret-key-change-in-production", "change-me"]):
            missing_settings.append(setting.upper())
    
    if missing_settings:
        raise ValueError(
            f"Missing required settings for production: {', '.join(missing_settings)}"
        )
