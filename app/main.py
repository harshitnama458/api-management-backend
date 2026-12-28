from fastapi import FastAPI
from fastapi.responses import JSONResponse
from app.routes import auth,api_key,protected,analytics,admin

app =  FastAPI()

app.include_router(auth.router)
app.include_router(api_key.router)
app.include_router(protected.router)
app.include_router(analytics.router)
app.include_router(admin.router)

@app.get("/",
         tags = ["Health Check"],
         summary = "Route to Check API health")
def health():
    return JSONResponse(status_code = 200,
                        content = {"status" : "healthy"})