from core.server import server
import inspect

print("Server attributes:")
for x in dir(server):
    if not x.startswith("_"):
        print(f" - {x}")

print("\nHas mount?", hasattr(server, "mount"))
print("Has include_router?", hasattr(server, "include_router"))
print("Has fastmcp_app?", hasattr(server, "fastmcp_app"))
