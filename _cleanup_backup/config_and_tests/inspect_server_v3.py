from core.server import server
import asyncio

async def check():
    app = server.http_app()
    print("App type:", type(app))
    print("App dir:", dir(app))
    
    if hasattr(app, "mount"):
        print("App has mount!")
    if hasattr(app, "include_router"):
        print("App has include_router!")

if __name__ == "__main__":
    asyncio.run(check())
