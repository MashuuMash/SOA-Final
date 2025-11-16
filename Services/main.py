from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .Routers import auth, itinerary, profile, group, destination, admin, report

gateway = FastAPI(title="API Gateway (BFF)")

# CORS middleware
gateway.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routers
gateway.include_router(auth.router)
gateway.include_router(itinerary.router)
gateway.include_router(profile.router)
gateway.include_router(group.router)
gateway.include_router(destination.router)
gateway.include_router(admin.router)
gateway.include_router(report.router)
