# Pocket Trip API Gateway & Microservices

**SOA Final Report | Itinerary and Travel Companion Platform**

---

## Overview

Pocket Trip is a short-trip planning application system built upon **Service-Oriented Architecture (SOA)** and **Microservices** principles. The system allows users to search, create travel itineraries, contribute locations, and find travel companions through independent, decoupled services.

## Core Features

* **User Authentication (Auth Service):** Handles user login, registration, and profile management.
* **Itinerary & Location (Itinerary Service):** Manages itinerary creation, editing, and searching/filtering of public routes.
* **Group & Companion (Itinerary Service):** Facilitates group creation, joining/leaving, and dedicated group chat features.
* **Location Services (Map Service):** Integrates Map4D for Geocoding and places search functionality.
* **Moderation & Reporting:** Implements a workflow for handling user reports (profiles, groups, reviews) and content moderation.

---

## System Architecture

The application follows an **API Gateway** pattern to route all external requests to the correct backend Microservices.

1.  **API Gateway (Port 8000):** Single entry point (BFF). Handles routing, JWT authentication, and request forwarding.
2.  **Auth Service (Port 8001):** Dedicated service for user identity, authentication, and role management.
3.  **Mail Service (Port 8002):** Independent service for sending transactional emails (e.g., password reset).
4.  **Map Service (Port 8003):** Provides location-based services (Map4D API integration).
5.  **Itinerary Service (Port 8004):** Core business logic and database management for itineraries, locations, and groups.

---

##  Setup & Running

### Prerequisites

* **Python 3.10+**
* **MySQL Server** (Database name: `travel_db`).
* **Service Configuration:** Map4D API Key is set in `key.env`.
* **Download Libraries:** pip install -r requirements.txt
### Quick Start Commands

**IMPORTANT:** Start all services sequentially. The Gateway must be the last one to start. Run each command in a separate terminal window.

| Service | Port | Startup Command |
| :--- | :--- | :--- |
| **1. Auth** | `8001` | python -m uvicorn Services.auth_service:auth_app --port 8001
| **2. Mail** | `8002` | python -m uvicorn Services.mail_service:mail_app --port 8002
| **3. Map** | `8003` | python -m uvicorn Services.map_service:map_app --port 8003
| **4. Itinerary** | `8004` | python -m uvicorn Services.itinerary_service:itinerary_app --port 8004
| **5. Gateway** | `8000` | python -m uvicorn Services.gateway:gateway --port 8000