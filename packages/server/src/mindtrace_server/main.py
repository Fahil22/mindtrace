"""
MindTrace Server - FastAPI application entry point.

Provides OTLP trace ingestion, REST API, and WebSocket streaming.
"""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from mindtrace_server.config import settings
from mindtrace_server.storage.duckdb import DuckDBStorage
from mindtrace_server.api import traces, spans, websocket
from mindtrace_server.collector import otlp_receiver


# Global storage instance
storage: DuckDBStorage


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Application lifespan manager.
    
    Handles startup and shutdown of resources like database connections.
    """
    global storage
    
    # Startup
    print(f"Starting MindTrace Server v0.1.0")
    print(f"Database: {settings.database_path}")
    
    storage = DuckDBStorage(settings.database_path)
    await storage.initialize()
    
    # Make storage available to routes
    app.state.storage = storage
    
    yield
    
    # Shutdown
    print("Shutting down MindTrace Server")
    await storage.close()


# Create FastAPI application
app = FastAPI(
    title="MindTrace Server",
    description="AI Agent Observability Platform - Trace Collection & Analysis API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(otlp_receiver.router, tags=["OTLP Collector"])
app.include_router(traces.router, prefix="/api", tags=["Traces"])
app.include_router(spans.router, prefix="/api", tags=["Spans"])
app.include_router(websocket.router, tags=["WebSocket"])


@app.get("/", tags=["Health"])
async def root():
    """Root endpoint with server info."""
    return {
        "name": "MindTrace Server",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


def run():
    """Run the server using uvicorn."""
    import uvicorn
    
    uvicorn.run(
        "mindtrace_server.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )


if __name__ == "__main__":
    run()
