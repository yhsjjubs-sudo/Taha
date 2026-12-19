"""Launch ARVAN AI's read-only MT5 bridge as a Windows executable."""
import os
import uvicorn
from backend.main import app

if __name__ == "__main__":
    uvicorn.run(app, host=os.getenv("ARVAN_HOST", "127.0.0.1"), port=int(os.getenv("ARVAN_PORT", "8000")))
