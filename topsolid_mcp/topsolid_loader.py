
import sys
import os
import clr

TOPSOLID_PATH = r"C:\Program Files\TOPSOLID\TopSolid 7.19\bin"

def load_dlls() -> None:
    """
    Load TopSolid .NET automation DLLs.
    Must be called BEFORE any TopSolid import.
    """
    if not os.path.exists(TOPSOLID_PATH):
        raise FileNotFoundError(f"TopSolid path not found: {TOPSOLID_PATH}")

    if TOPSOLID_PATH not in sys.path:
        sys.path.insert(0, TOPSOLID_PATH)

    dlls = [
        "TopSolid.Kernel.Automating",
        "TopSolid.Cad.Design.Automating",
        "TopSolid.Cad.Drafting.Automating",
    ]

    for dll in dlls:
        try:
            clr.AddReference(dll)
            print(f"[TopSolid] DLL loaded: {dll}")
        except Exception as e:
            raise RuntimeError(f"Failed to load {dll}: {e}")
