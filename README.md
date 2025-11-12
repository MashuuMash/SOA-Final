# SOA-Final
SOA - Final Report

- python -m uvicorn Services.auth_service:auth_app --port 8001
️- python -m uvicorn Services.mail_service:mail_app --port 8002
- python -m uvicorn Services.map_service:map_app --port 8003
- python -m uvicorn Services.itinerary_service:itinerary_app --port 8004
- python -m uvicorn Services.gateway:gateway --port 8000