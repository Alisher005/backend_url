import uvicorn
import asyncio
from database import init_db
from api.router import app


async def main():
    await init_db()
    print("==================================================")
    print("🚀 Education CRM Standalone REST API Backend Running!")
    print("🌐 Base URL: http://localhost:8000")
    print("📚 Interactive Swagger Docs: http://localhost:8000/docs")
    print("==================================================")
    config = uvicorn.Config(app=app, host="0.0.0.0", port=8000, log_level="info")
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":
    asyncio.run(main())
