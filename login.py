import os
import discord
from dotenv import load_dotenv
from pathlib import Path
from shared.intents import intents

def log_in():
    load_dotenv(
        dotenv_path=Path.cwd() / ".env",
        override=True,
    )
    client = discord.Client(intents=intents)
    api_key = os.environ.get("DISCORD_TOKEN")
    if not api_key:
        raise RuntimeError("Api key not found")
    identity_env = os.environ.get("AGE_IDENTITY_PATH")
    if not identity_env:
        raise RuntimeError("Age identity path not configured")
    identity_path = Path(identity_env).expanduser()
    if not identity_path.is_absolute():
        identity_path = (Path.cwd() / identity_path).resolve()
    if not identity_path.is_file():
        raise RuntimeError("Age identity file not found")
    if not os.access(identity_path, os.R_OK):
        raise RuntimeError("Age identity file is not readable")

    #special settings for running on WSL1 with Happ. Ignored unless there is a proxy variable set.
    
    system_proxy = (
        os.environ.get("https_proxy") or 
        os.environ.get("HTTPS_PROXY") or 
        os.environ.get("http_proxy") or 
        os.environ.get("HTTP_PROXY")
    )
    
    if system_proxy:
        client.http.proxy = system_proxy
    
    return client, api_key, identity_path
