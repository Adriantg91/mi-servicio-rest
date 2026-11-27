from fastapi import FastAPI

from src.shipments.router import router

app = FastAPI(title="Shipment Service", version="0.1.0")
app.include_router(router)
