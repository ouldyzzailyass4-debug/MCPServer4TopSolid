from topsolid_mcp.topsolid_loader import load_dlls

load_dlls()

from topsolid_mcp.tools import mcp

if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=5000
    )