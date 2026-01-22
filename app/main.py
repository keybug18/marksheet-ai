"""
Marksheet Extraction API - Main Application
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
import os
import time

# Load environment variables
load_dotenv()

# Import routers
from app.api.extract import router as extract_router

# Create FastAPI app
app = FastAPI(
    title="Marksheet Extraction API",
    description="AI-powered API for extracting structured data from academic marksheets",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

# Include routers
app.include_router(extract_router, prefix="/api", tags=["Extraction"])

# Root endpoint
@app.get("/", tags=["Health"])
async def root():
    """
    Root endpoint - API health check
    """
    return {
        "status": "healthy",
        "message": "Marksheet Extraction API is running",
        "version": "1.0.0",
        "endpoints": {
            "extraction": "/api/extract",
            "documentation": "/docs",
            "redoc": "/redoc"
        }
    }

# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Detailed health check with environment validation
    """
    health_status = {
        "status": "healthy",
        "timestamp": time.time(),
        "environment": {
            "google_api_key_set": bool(os.getenv("GOOGLE_API_KEY"))
        }
    }
    
    if not os.getenv("GOOGLE_API_KEY"):
        health_status["status"] = "degraded"
        health_status["warnings"] = ["GOOGLE_API_KEY not set"]
    
    return health_status

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for unhandled errors
    """
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "message": "An unexpected error occurred",
            "detail": str(exc) if os.getenv("DEBUG") else "Internal server error"
        }
    )

# Startup event
@app.on_event("startup")
async def startup_event():
    """
    Execute on application startup
    """
    print("=" * 50)
    print("🚀 Marksheet Extraction API Starting...")
    print("=" * 50)
    
    # Check environment variables
    if not os.getenv("GOOGLE_API_KEY"):
        print("⚠️  WARNING: GOOGLE_API_KEY not set!")
        print("   Set it in .env file or environment variables")
    else:
        print("✅ GOOGLE_API_KEY configured")
    
    print("=" * 50)
    print("📚 API Documentation: http://localhost:8000/docs")
    print("🔄 Health Check: http://localhost:8000/health")
    print("=" * 50)

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """
    Execute on application shutdown
    """
    print("=" * 50)
    print("👋 Marksheet Extraction API Shutting Down...")
    print("=" * 50)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )