"""
Main entry point for the Audio Translation API.
"""

import uvicorn
from api.main import app
from utils.config import get_config

if __name__ == "__main__":
    config = get_config()
    host = config.get("api.host", "0.0.0.0")
    port = config.get("api.port", 8000)
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info"
    )

