import os
from dotenv import load_dotenv
import asyncio
from classes.user import User
import discord
from functions.ai.history_manage import check_dialogue_history, summarize_dialogue_history
from functions.ai.prompts import system_prompt, normal_system_prompt, deep_system_prompt, ai_help_system_prompt
from functions.ai.ai_helper import request_with_file_tools
import mimetypes
import random

load_dotenv(
    dotenv_path=os.path.join(os.getcwd(), ".env"),
    override=True,
)
openrouter_api_key = os.environ.get("OPENROUTER_API_KEY")
prem_openrouter_api_key = (
    os.environ.get("PREMIUM_OPENROUTER_API_KEY")
    or openrouter_api_key
)

from openai import OpenAI
openrouter_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=openrouter_api_key,
)
prem_openrouter_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=prem_openrouter_api_key,
)

HISTORY_PAGE_LIMIT = 1700

AI_MODELS = [
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "particle-ai/particle-1:free",
    "nvidia/nemotron-3.5-super-vl:free",
    "nvidia/nemotron-3.5-lightning:free",
]

VISION_MODEL = "particle-ai/particle-1:free"

NORMAL_RETRIES = 3       # Total attempts per text model
VISION_RETRIES = 5       # Retries if the vision model returns 429
RETRY_DELAY_MIN = 5
RETRY_DELAY_MAX = 10

ai_settings_normal = {
    "timeout": 300,
    "system_prompt": normal_system_prompt,
}

ai_settings_deep = {
    "task": prem_openrouter_client.chat.completions.create,
    "model": "deepseek/deepseek-v4.1-flash-1214",
    "extra_body": {
        "provider": {
            "order": ["anyscale"],
            "allow_fallbacks": False,
        },
        "tools": [
                {
                    "type": "openrouter:web_search",
                    "parameters": {
                        #"engine": "parallel",
                        "engine": "perplexity",
                        "mode": "fast",
                        "max_results": 5,
                        "max_total_results": 10,
                        "max_uses": 2,
                    },
                }
            ],
        },
    "timeout": 300,
    "system_prompt": deep_system_prompt,
}

async def ai_deep(client, message, content):
    if content.casefold() == "help" or content.casefold().startswith("help "):
        args = content[4:].strip()
        return await ai_help(client, message, args)
    await make_ai_call(client, message, content, mode="deep")

async def ai_help(client, message, content):
    if not content.strip():
        raw = message.content.casefold()

        if (
            raw.startswith("уву")
            or " помощь" in raw
            or " ии" in raw
        ):
            from functions.help_ru import help_ru
            return await help_ru(client, message, "")

        from functions.help import help
        return await help(client, message, "")

    return await make_ai_call(
        client, message, content, mode="help"
    )

async def ai_mode(client, message, content):
    COMMANDS = {
        "ask": make_ai_call,
        "clear": clear,
        "view": view,
        "switch": switch,
        "browse": browse,
        "help": ai_help,
        "помощь": ai_help,
    }
    for command in COMMANDS:
        if content.casefold() == command or content.casefold().startswith(command + " "):
            args = content[len(command):].strip()
            handler = COMMANDS[command]
            return await handler(client, message, args)
    return await make_ai_call(client, message, content)
    #return await message.channel.send("Invalid syntax. Usage: uwu ai ask/clear/view/switch/browse.")


async def make_ai_call(client, message, content, mode="normal"):
    waiting_msg = await message.channel.send(
        "Awaiting response from the model...\n"
        "Note: please check important information."
    )

    response = None

    if mode == "help":
        messages = [
            {
                "role": "system",
                "content": ai_help_system_prompt,
            },
            {
                "role": "user",
                "content": content,
            },
        ]

        for model in AI_MODELS:
            print(f"[AI Help] Trying model: {model}")

            response = await request_with_file_tools(
                request_model,
                openrouter_client,
                model,
                messages,
                ai_settings_normal["timeout"],
                NORMAL_RETRIES,
            )

            if response is not None:
                break

    else:
        user = User(message.author.id)
        dialogue_name = user.selected_ai_dialogue

        images = get_image_attachments(message)

        # Keep history textual; image URLs are temporary.
        history_content = content

        if images:
            image_note = (
                f"[User attached {len(images)} image(s).]"
            )
            history_content = (
                f"{content}\n{image_note}".strip()
            )

        history, healthy = await history_size_check(
            message,
            user,
            dialogue_name,
            history_content,
        )

        if not healthy:
            await waiting_msg.delete()
            return

        messages = [
            {
                "role": "system",
                "content": (
                    system_prompt.strip()
                    + "\n\n"
                    + (
                        deep_system_prompt
                        if mode == "deep"
                        else normal_system_prompt
                    ).strip()
                ),
            },
            *history,
            {
                "role": "user",
                "content": build_user_content(content, images),
            },
        ]

        if mode == "deep":
            # Preserve the existing Deep Mode routing.
            settings = ai_settings_deep

            try:
                response = await asyncio.wait_for(
                    asyncio.to_thread(
                        settings["task"],
                        model=settings["model"],
                        extra_body=settings["extra_body"],
                        messages=messages,
                    ),
                    timeout=settings["timeout"],
                )

            except Exception as exc:
                print(f"[AI] Deep Mode error: {exc}")

        elif images:
            # Vision requests are handled exclusively by Particle.
            response = await request_model(
                openrouter_client,
                VISION_MODEL,
                messages,
                ai_settings_normal["timeout"],
                VISION_RETRIES + 1,
            )

        else:
            # Text-only fallback chain.
            for model in AI_MODELS:
                print(f"[AI] Trying model: {model}")

                response = await request_model(
                    openrouter_client,
                    model,
                    messages,
                    ai_settings_normal["timeout"],
                    NORMAL_RETRIES,
                )

                if response is not None:
                    break

    if response is None or not response.choices:
        await waiting_msg.delete()
        return await message.channel.send(
            "The AI service is temporarily unavailable. "
            "Please try again later."
        )

    answer = response.choices[0].message.content

    if not answer:
        await waiting_msg.delete()
        return await message.channel.send(
            "The AI model returned an empty response. "
            "Please try again later."
        )

    # Save only successful exchanges from regular AI modes.
    if mode != "help":
        user.add_message_to_ai_dialogue(
            dialogue_name,
            {
                "role": "user",
                "content": history_content,
            },
        )

        user.add_message_to_ai_dialogue(
            dialogue_name,
            {
                "role": "assistant",
                "content": answer,
            },
        )

    full_response = (
        f"Response from **{response.model}**:\n\n{answer}"
    )

    await send_long_message(message.channel, full_response)
    await waiting_msg.delete()


async def clear(client, message, args):
    user = User(message.author.id)
    if not user.clear_selected_ai_dialogue():
        return await message.channel.send("The selected dialogue is missing or corrupted.")
    return await message.channel.send("Done!")

async def browse(client, message, args):
    user = User(message.author.id)
    text = f"**{message.author.display_name}**'s AI dialogues:"
    counter = 0
    for dialogue in user.ai_dialogues:
        counter += 1
        text += f"\n{counter}. _{dialogue}_"
    await message.channel.send(text)

async def switch(client, message, args):
    user = User(message.author.id)
    name = args.strip()
    user.set_selected_ai_dialogue(name)
    await message.channel.send(f"Done! Selected ai dialogue set to **{name}**.")

async def send_long_message(channel, text, limit=1900):
    while text:
        if len(text) <= limit:
            chunk = text
            text = ""
        else:
            split_at = text.rfind("\n", 0, limit)
            if split_at == -1:
                split_at = limit

            # Do not split inside a Markdown code fence.
            fence_start = text.rfind("```", max(0, split_at - 2), split_at + 1)
            if fence_start != -1 and fence_start < split_at < fence_start + 3:
                split_at = fence_start

            # Avoid an empty chunk if the fence starts at position 0.
            if split_at == 0:
                split_at = limit

            chunk = text[:split_at]
            text = text[split_at:].lstrip("\n")

        await channel.send(chunk)


async def history_size_check(message, user, dialogue_name, content):
    history = user.ai_dialogues.get(dialogue_name, [])
    history_status = check_dialogue_history(
        history,
        additional_content=content,
    )
    if not history_status["needs_compression"]:
        return history, True
    print(
        f"Dialogue {dialogue_name}: "
        f"{history_status['estimated_tokens']} estimated tokens. "
        "Starting summarization."
    )
    compressed = await summarize_dialogue_history(
        user,
        dialogue_name,
        additional_content=content,
    )
    # Reload history because successful compression updates PrivateStore.
    history = user.ai_dialogues.get(dialogue_name, [])
    remaining_status = check_dialogue_history(
        history,
        additional_content=content,
    )
    if remaining_status["needs_compression"]:
        print(
            f"Dialogue {dialogue_name}: "
            f"history still exceeds the limit "
            f"({remaining_status['estimated_tokens']} / "
            f"{remaining_status['limit']} estimated tokens). "
            f"Compression successful: {compressed}."
        )
        await message.channel.send(
            "Dialogue history is too large and could not be "
            "compressed sufficiently. Please try again later."
        )
        return [], False
    return history, True


def build_history_pages(history):
    """Splits dialogue history into Discord-sized pages."""
    pages = []
    current_page = ""
    for index, msg in enumerate(history, start=1):
        role = msg.get("role", "unknown")
        content = str(msg.get("content", ""))
        entry = f"\n**{index}. {role}**:\n{content}\n"
        # Split exceptionally long individual messages.
        while len(entry) > HISTORY_PAGE_LIMIT:
            available = HISTORY_PAGE_LIMIT - len(current_page)
            if available <= 0:
                pages.append(current_page)
                current_page = ""
                continue
            chunk = entry[:available]
            entry = entry[available:]
            current_page += chunk
            pages.append(current_page)
            current_page = ""
        if len(current_page) + len(entry) > HISTORY_PAGE_LIMIT:
            pages.append(current_page)
            current_page = ""
        current_page += entry
    if current_page:
        pages.append(current_page)
    return pages or ["The dialogue is empty."]

class HistoryView(discord.ui.View):
    def __init__(self, pages, history_status):
        super().__init__(timeout=180)
        self.pages = pages
        self.history_status = history_status
        # Start with the newest page.
        self.current_page = len(pages) - 1
        self.update_buttons()
    def update_buttons(self):
        self.first_page.disabled = self.current_page == 0
        self.previous_page.disabled = self.current_page == 0
        self.next_page.disabled = (
            self.current_page >= len(self.pages) - 1
        )
    def get_content(self):
        estimated = self.history_status["estimated_tokens"]
        limit = self.history_status["limit"]
        percentage = estimated / limit * 100 if limit else 0

        return (
            f"**Dialogue history: {self.dialogue_name}**\n"
            f"Page {self.current_page + 1} / {len(self.pages)}\n"
            f"History size: **{estimated:,} / {limit:,} tokens** "
            f"({percentage:.1f}%)\n"
            f"{'─' * 30}\n"
            f"{self.pages[self.current_page]}"
        )
    @discord.ui.button(
        label="⏮️",
        style=discord.ButtonStyle.secondary,
    )
    async def first_page(self, interaction, button):
        self.current_page = 0
        self.update_buttons()
        await interaction.response.edit_message(
            content=self.get_content(),
            view=self,
        )
    @discord.ui.button(
        label="◀️",
        style=discord.ButtonStyle.primary,
    )
    async def previous_page(self, interaction, button):
        if self.current_page > 0:
            self.current_page -= 1

        self.update_buttons()
        await interaction.response.edit_message(
            content=self.get_content(),
            view=self,
        )
    @discord.ui.button(
        label="▶️",
        style=discord.ButtonStyle.primary,
    )
    async def next_page(self, interaction, button):
        if self.current_page < len(self.pages) - 1:
            self.current_page += 1

        self.update_buttons()
        await interaction.response.edit_message(
            content=self.get_content(),
            view=self,
        )

async def view(client, message, args):
    user = User(message.author.id)
    dialogue_name = user.selected_ai_dialogue
    dialogue = user.ai_dialogues.get(dialogue_name)
    if not isinstance(dialogue, list):
        return await message.channel.send(
            "The selected dialogue is missing or corrupted."
        )
    if not dialogue:
        return await message.channel.send(
            f"The selected dialogue **{dialogue_name}** is empty!"
        )
    history_status = check_dialogue_history(dialogue)
    pages = build_history_pages(dialogue)
    view = HistoryView(pages, history_status)
    view.dialogue_name = dialogue_name
    await message.channel.send(
        content=view.get_content(),
        view=view,
    )

def get_image_attachments(message):
    """Return image attachments from a Discord message."""
    images = []

    for attachment in message.attachments:
        content_type = attachment.content_type

        if not content_type:
            content_type, _ = mimetypes.guess_type(attachment.filename)

        if content_type and content_type.startswith("image/"):
            images.append(attachment)

    return images


def get_retry_delay(exc):
    """Extract Retry-After from an OpenRouter error."""
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None)

    if headers:
        value = headers.get("retry-after")
        if value:
            try:
                return max(0, float(value))
            except (TypeError, ValueError):
                pass

    body = getattr(exc, "body", None)

    if isinstance(body, dict):
        error = body.get("error") or {}
        metadata = error.get("metadata") or {}
        value = metadata.get("retry_after_seconds")

        if value is not None:
            try:
                return max(0, float(value))
            except (TypeError, ValueError):
                pass

    return random.uniform(RETRY_DELAY_MIN, RETRY_DELAY_MAX)


def is_retryable_error(exc):
    """Determine whether an API error is temporary."""
    status = getattr(exc, "status_code", None)

    if status == 429:
        return True

    if status in (500, 502, 503, 504):
        return True

    # Connection errors and timeouts have no HTTP status.
    return status is None


def build_user_content(content, images):
    """Build OpenAI-compatible text/image content."""
    if not images:
        return content

    parts = []

    if content.strip():
        parts.append({
            "type": "text",
            "text": content,
        })

    for attachment in images:
        parts.append({
            "type": "image_url",
            "image_url": {
                "url": attachment.url,
            },
        })

    return parts


async def request_model(client, model, messages, timeout, attempts, tools=None):
    """Request one model with controlled retries."""
    # Disable SDK-level retries: all retries are managed here.
    task = client.with_options(max_retries=0).chat.completions.create

    for attempt in range(1, attempts + 1):
        try:
            response = await asyncio.wait_for(
                asyncio.to_thread(
                    task,
                    model=model,
                    messages=messages,
                    **({"tools": tools} if tools else {}),
                ),
                timeout=timeout,
            )

            if not response.choices:
                raise ValueError("Model returned no choices.")

            rmsg = response.choices[0].message

            if not rmsg.content and not rmsg.tool_calls:
                raise ValueError("Model returned empty content.")

            return response
        except TimeoutError:
            print(
                f"[AI] {model}: timed out after "
                f"{timeout}s. Skipping this model."
            )
            return None
        except Exception as exc:
            retryable = is_retryable_error(exc)

            if not retryable or attempt >= attempts:
                print(
                    f"[AI] {model}: failed on attempt "
                    f"{attempt}/{attempts}: {exc}"
                )
                return None

            delay = get_retry_delay(exc)

            print(
                f"[AI] {model}: attempt {attempt}/{attempts} failed "
                f"({getattr(exc, 'status_code', type(exc).__name__)}). "
                f"Retrying in {delay:.1f}s."
            )

            await asyncio.sleep(delay)

    return None