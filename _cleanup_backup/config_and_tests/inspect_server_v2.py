from core.server import server
import inspect

print("Type of server.http_app:", type(server.http_app))
print("\nHelp for server.mount:")
help(server.mount)
