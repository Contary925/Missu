from datetime import datetime, timezone

async def ping(message, content):
    if not content:
        ping_duration_seconds = (datetime.now(timezone.utc) - message.created_at).total_seconds()
        await message.channel.send(f"Pong! {max(0, int(ping_duration_seconds*1000))} ms")
    if content:
        if not " " in content:
            await message.channel.send(check_site(content))
        else:
            url, success_msg = content.split(" ", maxsplit=1)
            if not getattr(message, "is_interaction", False):
                await message.add_reaction("👍")
            await monitor_website(
                channel=message.channel,
                url=url,
                success_msg=success_msg,
                interval=300,
            )

import socket
from urllib.parse import urlparse
import requests

# Словарь с понятными описаниями кодов
HTTP_DESCRIPTIONS = {
    200: "OK — страница успешно загружена",
    201: "Created — ресурс создан",
    204: "No Content — запрос выполнен, но тело ответа пустое",
    301: "Moved Permanently — постоянный редирект на новый адрес",
    302: "Found — временный редирект",
    304: "Not Modified — страница не менялась (кэш)",
    400: "Bad Request — сервер не понял запрос (ошибка в URL или заголовках)",
    401: "Unauthorized — требуется авторизация (логин/пароль или токен)",
    403: "Forbidden — доступ запрещён (возможно, блокировка по IP, User-Agent или защита Cloudflare)",
    404: "Not Found — страница не найдена (неверный адрес или удалена)",
    405: "Method Not Allowed — сервер запрещает GET-запросы к этому адресу",
    408: "Request Timeout — сервер слишком долго ждал запрос",
    429: "Too Many Requests — сработала защита от частых запросов (Rate Limit)",
    500: "Internal Server Error — внутренняя ошибка на стороне сервера (упал бэкенд/скрипт)",
    502: "Bad Gateway — прокси-сервер (например, Nginx/Cloudflare) не получил ответ от основного сервера",
    503: "Service Unavailable — сервер временно недоступен (перегрузка или техработы)",
    504: "Gateway Timeout — основной сервер не успел ответить прокси-серверу вовремя",
}

def check_site(url: str, timeout: int = 10) -> str:
    if not urlparse(url).scheme:
        url = "https://" + url
    
    parsed = urlparse(url)
    host = parsed.hostname
    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    # 1. DNS + TCP проверка
    try:
        with socket.create_connection((host, port), timeout=timeout):
            pass
    except Exception as e:
        return f"❌ **{url}**\n🔴 Сайт недоступен (TCP/DNS): `{e}`"

    # 2. HTTP запрос (добавляем User-Agent, чтобы реже получать ложные 403)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    try:
        r = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        status = r.status_code
        emoji = "🟢" if 200 <= status < 400 else "🟡" if 400 <= status < 500 else "🔴"
        server = r.headers.get("Server", "не указан")
        ctype = r.headers.get("Content-Type", "не указан")
        rtime = f"{r.elapsed.total_seconds():.2f}s"
        final_url = f"<{r.url}>" if r.url != url else "—"
        
        # Расшифровка статуса
        status_info = HTTP_DESCRIPTIONS.get(
            status, 
            f"{r.reason} — нестандартный код ответа" if r.reason else "Неизвестный статус"
        )

        # 3. Дополнительная диагностика проблем на странице
        notes = []
        text_lower = r.text.lower()
        
        if status == 200 and len(r.content) == 0:
            notes.append("⚠️ Сервер вернул 200 OK, но страница абсолютно пустая")
        if "cf-mitigated" in r.headers or ("cloudflare" in server.lower() and status in (403, 503)):
            notes.append("🛡️ Запрос заблокирован защитой Cloudflare (капча/JS-проверка)")
        if len(r.history) > 0:
            notes.append(f"↪️ Было редиректов: {len(r.history)}")
        if "text/html" in ctype and "<title>" not in text_lower and status == 200:
            notes.append("⚠️ HTML-страница без тега `<title>` (возможно, сломана вёрстка или заглушка)")

        notes_block = ""
        if notes:
            notes_block = "\n" + "\n".join(f"└ {note}" for note in notes)

    except requests.exceptions.SSLError as e:
        return f"🔒 **{url}**\n🔴 Проблема с SSL-сертификатом (просрочен или невалиден): `{e}`"
    except requests.exceptions.Timeout:
        return f"⏳ **{url}**\n🔴 Таймаут ({timeout}с) — сайт открыл соединение, но не отдал страницу"
    except Exception as e:
        return f"❌ **{url}**\n🔴 Ошибка HTTP: `{e}`"

    # 4. Формируем строку для Discord
    return (
        f"{emoji} **{url}**\n"
        f"└ Статус: **{status}** ({rtime}) — *{status_info}*\n"
        f"└ Server: `{server}`\n"
        f"└ Content-Type: `{ctype}`\n"
        f"└ Final URL: {final_url}"
        f"{notes_block}"
    )

import aiohttp
import asyncio

async def monitor_website(channel, url, success_msg, interval=300):
    """
    Мониторит сайт раз в 5 минут (или другое время в секундах, если указано).
    При успешном ответе (status < 300) отправляет сообщение в канал.
    Args:
        channel: discord.py объект канала (discord.TextChannel)
        url: URL сайта для мониторинга
        success_msg: сообщение при успешном ответе (по умолчанию "Сайт доступен")
    """
    if not urlparse(url).scheme:
        url = "https://" + url
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                async with session.get(url) as response:
                    if response.status < 300:
                        return await channel.send(success_msg)
                    if response.status != 503:
                        await channel.send(f"Изменился статус код: {response.status}")
                    print(f"Статус код ответа с {url}: {response.status}")
                await asyncio.sleep(interval)
            except Exception as e:
                print(e)
                await asyncio.sleep(interval)