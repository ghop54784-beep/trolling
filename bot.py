import asyncio

try:
    asyncio.get_event_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

import pyrogram.utils

def patched_get_peer_type(peer_id: int) -> str:
    if peer_id < 0:
        if peer_id <= -1000000000000:
            return "channel"
        if peer_id <= -1000:
            return "chat"
    return "user" if peer_id > 0 else "unknown"

pyrogram.utils.get_peer_type = patched_get_peer_type

import json
import os
from pyrogram import Client, filters
from pyrogram.errors import FloodWait
from pyrogram.types import Message

API_ID = 38739967
API_HASH = "6818f9aee35a092c2bc9f89de6d3d0ad"
SESSION_NAME = "troll"
TEMPLATES_FILE = "templates.json"

app = Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH)

templates = {}
current_troll_task: asyncio.Task | None = None

def load_templates():
    global templates
    if os.path.exists(TEMPLATES_FILE):
        with open(TEMPLATES_FILE, "r", encoding="utf-8") as f:
            templates = json.load(f)
    else:
        templates = {}

def save_templates():
    with open(TEMPLATES_FILE, "w", encoding="utf-8") as f:
        json.dump(templates, f, ensure_ascii=False, indent=4)

@app.on_message(filters.command("add", prefixes="."))
async def add_template(client: Client, message: Message):
    if len(message.command) < 3:
        try:
            await message.reply("❌ `.add 1 текст шаблона`")
            await asyncio.sleep(0.1)
            await message.delete()
        except:
            pass
        return

    num = message.command[1]
    text = " ".join(message.command[2:])

    templates[num] = text
    save_templates()

    try:
        msg = await message.reply(f"✅ Шаблон {num} сохранён ({len(text.split())} слов)")
        await asyncio.sleep(0.1)
        await msg.delete()
        await message.delete()
    except:
        pass

@app.on_message(filters.command("troll", prefixes="."))
async def start_troll(client: Client, message: Message):
    global current_troll_task

    if len(message.command) < 3:
        try:
            await message.delete()
        except:
            pass
        return

    num = message.command[1]
    try:
        speed = float(message.command[2])
        if speed < 0.05:
            speed = 0.05
    except ValueError:
        try:
            await message.delete()
        except:
            pass
        return

    if num not in templates:
        try:
            await message.delete()
        except:
            pass
        return

    words = templates[num].split()
    if not words:
        try:
            await message.delete()
        except:
            pass
        return

    chat_id = message.chat.id

    # Удаляем команду .troll сразу
    try:
        await message.delete()
    except:
        pass

    # Короткое уведомление → тоже удаляем
    try:
        start_msg = await client.send_message(chat_id, "🚀")
        await asyncio.sleep(0.1)
        await start_msg.delete()
    except:
        pass

    # Если уже идёт — не запускаем новый
    if current_troll_task and not current_troll_task.done():
        try:
            tmp = await client.send_message(chat_id, "⚠️ Уже работает")
            await asyncio.sleep(0.1)
            await tmp.delete()
        except:
            pass
        return

    # Запускаем в фоне
    current_troll_task = asyncio.create_task(
        troll_worker(client, chat_id, words, speed)
    )


async def troll_worker(client: Client, chat_id: int, words: list[str], speed: float):
    global current_troll_task

    try:
        for word in words:
            if current_troll_task is None or current_troll_task.cancelled():
                return

            try:
                await client.send_message(chat_id, word)
                await asyncio.sleep(speed + 0.02 + (0.08 * (hash(word) % 100 / 100)))  # лёгкий jitter
            except FloodWait as e:
                await asyncio.sleep(e.value + 1)
            except Exception as ex:
                print(f"Ошибка отправки слова: {ex}")
                break
    finally:
        current_troll_task = None


@app.on_message(filters.command("stop", prefixes="."))
async def stop_troll(client: Client, message: Message):
    global current_troll_task

    chat_id = message.chat.id

    # Удаляем команду .stop сразу
    try:
        await message.delete()
    except:
        pass

    if current_troll_task is None or current_troll_task.done():
        return  # тихо уходим, ничего не пишем

    current_troll_task.cancel()
    current_troll_task = None

    # Короткое подтверждение → удаляем
    try:
        stop_msg = await client.send_message(chat_id, "🛑")
        await asyncio.sleep(0)
        await stop_msg.delete()
    except:
        pass

@app.on_message(filters.command("templates", prefixes="."))
async def list_templates(client: Client, message: Message):
    if not templates:
        try:
            msg = await message.reply("📭 Нет шаблонов")
            await asyncio.sleep(0.1)
            await msg.delete()
            await message.delete()
        except:
            pass
        return

    txt = "📋 Шаблоны:\n\n"
    for n in sorted(templates):
        t = templates[n]
        preview = (t[:40] + "...") if len(t) > 40 else t
        txt += f"  {n} → {preview}  ({len(t.split())} слов)\n"

    try:
        msg = await message.reply(txt)
        await asyncio.sleep(0.1)
        await msg.delete()
        await message.delete()
    except:
        pass

if __name__ == "__main__":
    load_templates()
    print("Userbot запущен")
    print("Команды (все самоудаляющиеся):")
    print("  .add <номер> <текст>")
    print("  .troll <номер> <скорость>")
    print("  .stop")
    print("  .templates")
    app.run()