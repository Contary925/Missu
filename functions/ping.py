from datetime import datetime, timezone
import requests
import socket
from urllib.parse import urlparse

async def ping(message, content):
    if not content:
        ping_duration_seconds = (datetime.now(timezone.utc) - message.created_at).total_seconds()
        await message.channel.send(f"Pong! {max(0, int(ping_duration_seconds*1000))} ms")
    if content:
        await message.channel.send(check_site(content))

def check_site(url: str, timeout: int = 10) -> str:
    # Добавляем схему, если забыли
    if not urlparse(url).scheme:
        url = "https://" + url
    
    parsed = urlparse(url)
    host = parsed.hostname
    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    # 1. DNS + TCP проверка (быстрая, до HTTP)
    try:
        socket.create_connection((host, port), timeout=timeout)
        tcp_status = "✅ TCP OK"
    except Exception as e:
        return f"❌ **{url}**\n🔴 Сайт недоступен (TCP/DNS): `{e}`"

    # 2. HTTP запрос
    try:
        r = requests.get(url, timeout=timeout, allow_redirects=True)
        status = r.status_code
        emoji = "🟢" if 200 <= status < 400 else "🟡" if 400 <= status < 500 else "🔴"
        server = r.headers.get("Server", "не указан")
        ctype = r.headers.get("Content-Type", "не указан")
        rtime = f"{r.elapsed.total_seconds():.2f}s"
        final_url = r.url if r.url != url else "—"
    except requests.exceptions.Timeout:
        return f"⏳ **{url}**\n🔴 Таймаут ({timeout}с)"
    except Exception as e:
        return f"❌ **{url}**\n🔴 Ошибка HTTP: `{e}`"

    # 3. Формируем строку для Discord
    return (
        f"{emoji} **{url}**\n"
        f"└ Статус: **{status}** ({rtime})\n"
        f"└ Server: `{server}`\n"
        f"└ Content-Type: `{ctype}`\n"
        f"└ Final URL: <{final_url}>"
    )