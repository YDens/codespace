import asyncio
import json
import os
from pathlib import Path
import re
import unicodedata


SEND_VERB = r"(?:отправь|отправить|напиши|написать|пришли|перешли)"
MESSAGE = re.compile(
    rf"\b{SEND_VERB}\s+(?P<recipient>.+?)\s+(?:сообщение|текст)[\s:,-]+(?P<text>.+)",
    re.IGNORECASE | re.DOTALL,
)
TELEGRAM = re.compile(r"\b(?:в\s+)?(?:телеграм(?:е|м)?|telegram)\b", re.IGNORECASE)


def normalize_alias(value):
    value = unicodedata.normalize("NFKC", value).casefold().replace("ё", "е")
    return " ".join(value.strip(" \t«»\"“”").split())


def telegram_command(task, original):
    match = MESSAGE.fullmatch(task)
    if not match:
        if TELEGRAM.search(task) and re.search(rf"\b{SEND_VERB}\b", task, re.IGNORECASE):
            return ()
        return None

    def alias_for(command):
        alias = TELEGRAM.sub("", command["recipient"]).strip()
        return normalize_alias(re.sub(r"^в\s+", "", alias, flags=re.IGNORECASE))

    alias = alias_for(match)
    if not TELEGRAM.search(match["recipient"]) and alias in {"блокнот", "блокноте"}:
        return None
    if isinstance(original, str):
        original_match = MESSAGE.search(original.strip())
        if original_match and alias_for(original_match) == alias:
            match = original_match
    message = match["text"].strip()
    if len(message) >= 2 and (message[0], message[-1]) in {("«", "»"), ('"', '"'), ("“", "”")}:
        message = message[1:-1].strip()
    return (alias, message) if alias and message else ()


class TelegramSender:
    def __init__(self, api_id, api_hash):
        self.api_id = api_id
        self.api_hash = api_hash
        self.directory = Path(os.environ["LOCALAPPDATA"]) / "AlicePc"
        self.allowlist_path = self.directory / "telegram_recipients.json"
        self.session_path = self.directory / "telegram.session"

    def recipients(self):
        if not self.allowlist_path.is_file():
            return {}
        data = json.loads(self.allowlist_path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("Разрешённые получатели должны быть объектом JSON.")
        recipients = {}
        for alias, peer in data.items():
            normalized = normalize_alias(alias)
            if not normalized or normalized in recipients or type(peer) is not int or not peer:
                raise ValueError("Проверьте уникальность имён и числовые ID в списке получателей.")
            recipients[normalized] = peer
        return recipients

    def client(self):
        if not self.api_id.isdecimal() or not self.api_hash:
            raise ValueError("Добавьте TELEGRAM_API_ID и TELEGRAM_API_HASH в .env.")
        try:
            from telethon import TelegramClient
        except ImportError as error:
            raise ValueError("Установите Telethon из requirements.txt.") from error
        return TelegramClient(
            str(self.session_path), int(self.api_id), self.api_hash,
            receive_updates=False, connection_retries=0, request_retries=0,
            flood_sleep_threshold=0, auto_reconnect=False,
        )

    async def login(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        client = self.client()
        try:
            await client.start()
        finally:
            await client.disconnect()

    async def add(self, target, aliases):
        aliases = [normalize_alias(alias) for alias in aliases]
        if any(not alias for alias in aliases):
            raise ValueError("Голосовое имя не может быть пустым.")
        if not self.session_path.is_file():
            raise ValueError("Сначала выполните вход в Telegram через --telegram-login.")
        client = self.client()
        from telethon import utils
        try:
            await client.connect()
            if not await client.is_user_authorized():
                raise ValueError("Сессия Telegram не авторизована. Выполните --telegram-login.")
            if target == "me" or target.startswith("@"):
                entity = await client.get_entity(target)
            else:
                matches = []
                async for dialog in client.iter_dialogs():
                    if normalize_alias(dialog.name or "") == normalize_alias(target):
                        matches.append(dialog.entity)
                if len(matches) != 1:
                    raise ValueError("Укажите уникальное точное название чата или @username.")
                entity = matches[0]
            peer = utils.get_peer_id(entity)
            recipients = self.recipients()
            if any(alias in recipients and recipients[alias] != peer for alias in aliases):
                raise ValueError("Одно из имён уже связано с другим чатом. Исправьте список вручную.")
            label = utils.get_display_name(entity)
            if input(f"Разрешить чат «{label}» ({peer}) для {', '.join(aliases)}? [да/нет] ").strip().casefold() != "да":
                print("Список получателей не изменён.")
                return
            recipients.update(dict.fromkeys(aliases, peer))
            temp_path = self.allowlist_path.with_suffix(".tmp")
            temp_path.write_text(json.dumps(recipients, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            temp_path.replace(self.allowlist_path)
            print(f"Получатели сохранены в {self.allowlist_path}")
        finally:
            await client.disconnect()

    def send(self, task):
        alias, message = task
        try:
            peer = self.recipients().get(alias)
        except (OSError, ValueError):
            return "Не удалось прочитать список разрешённых чатов Telegram."
        if peer is None:
            return "Этого получателя нет в разрешённом списке. Сообщение не отправлено."
        if not self.session_path.is_file():
            return "Сначала выполните вход в Telegram через --telegram-login."
        try:
            return asyncio.run(asyncio.wait_for(self.send_to_peer(peer, message), timeout=12))
        except TimeoutError:
            return "Telegram не подтвердил отправку. Проверьте чат перед повтором."
        except Exception as error:
            print(f"Ошибка Telegram: {type(error).__name__}", flush=True)
            return "Telegram не подтвердил отправку. Проверьте чат перед повтором."

    async def send_to_peer(self, peer, message):
        client = self.client()
        try:
            await client.connect()
            if not await client.is_user_authorized():
                return "Сессия Telegram не авторизована. Выполните --telegram-login."
            sent = await client.send_message(peer, message, parse_mode=None, link_preview=False)
            if sent.chat_id == peer and sent.id:
                return "Сообщение отправлено."
            return "Telegram не подтвердил отправку в нужный чат. Проверьте результат."
        finally:
            await client.disconnect()
