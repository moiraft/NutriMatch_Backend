# -*- coding: utf-8 -*-
import config
from nm_routes.ai_routes import ai_router

import uvicorn
from fastapi import FastAPI
from langsmith import Client


def create_app():
    app = FastAPI(title="NutriMatch API")
    app.include_router(ai_router)   
    return app

app = create_app()
Client().flush()


if __name__ == "__main__":
    uvicorn.run("app:app", host="127.0.0.1", port=5000, reload=False)
