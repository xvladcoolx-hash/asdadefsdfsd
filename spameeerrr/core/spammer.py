import asyncio
import random
import re
from telethon import TelegramClient, functions, types
from telethon.errors import (
    FloodWaitError, PeerFloodError, UserBannedInChannelError,
    ChatWriteForbiddenError, MessageTooLongError, ButtonUserPrivacyRestrictedError,
    UsernameNotOccupiedError, UsernameInvalidError
)
from .config import ConfigManager

class SpammerEngine:
    def __init__(self, client: TelegramClient, config_mgr: ConfigManager):
        self.client = client
        self.config_mgr = config_mgr
        self.delays = config_mgr.get_delays()
        
        self.sent_count = 0
        self.failed_count = 0
        self.forward_count = 0
        self.user_counter = 0
        self.consecutive_failures = 0
        self.max_consecutive_failures = 3

    def parse_delay_input(self, delay_str):
        if '-' in str(delay_str):
            try:
                min_delay, max_delay = map(int, str(delay_str).split('-'))
                return random.randint(min_delay, max_delay)
            except:
                return int(delay_str) if str(delay_str).isdigit() else 5
        else:
            return int(delay_str) if str(delay_str).isdigit() else 5

    async def simulate_typing(self, entity):
        duration_str = self.delays.get('typing_duration', "1-2")
        typing_duration = self.parse_delay_input(duration_str)
        
        try:
            typing_duration = min(typing_duration, 3)
            await self.client(functions.messages.SetTypingRequest(
                peer=entity,
                action=types.SendMessageTypingAction()
            ))
            await asyncio.sleep(typing_duration)
        except Exception as e:
            print(f"   ⚠️  Ошибка симуляции набора: {e}")

    async def enhanced_spam_check(self):
        print("🛡️  ЗАПУСК ПРОВЕРКИ СПАМ-БЛОКА...")
        try:
            spam_bot = await self.client.get_entity('@SpamBot')
            await self.client.send_message(spam_bot, '/start')
            
            await asyncio.sleep(5) # Ждем ответа

            spam_messages = []
            async for message in self.client.iter_messages(spam_bot, limit=3):
                if message.sender_id == spam_bot.id and message.text:
                    spam_messages.append(message.text)

            if not spam_messages:
                print("⚠️  @SpamBot не ответил, продолжаю работу")
                return True

            full_text = " ".join(spam_messages).lower()
            
            no_restriction_keywords = [
                'good', 'no limits', 'you can', 'you’re allowed', 'no restrictions',
                'свободен', 'нет ограничений', 'все хорошо', 'ограничений нет'
            ]
            
            restriction_keywords = [
                'spam', 'block', 'restriction', 'ban', 'banned', 'limit', 'suspended',
                'спам', 'блок', 'ограничен', 'заблокирован', 'нарушение', 'нельзя'
            ]

            for keyword in no_restriction_keywords:
                if keyword in full_text:
                    print(f"✅ Ограничений нет ('{keyword}')")
                    self.consecutive_failures = 0
                    return True

            for keyword in restriction_keywords:
                if keyword in full_text:
                    print(f"❌ ОБНАРУЖЕНЫ ОГРАНИЧЕНИЯ! ('{keyword}')")
                    return False

            print("⚠️  Статус неясен, продолжаю работу")
            return True

        except Exception as e:
            print(f"❌ Ошибка проверки спам-блока: {e}")
            return True

    async def safe_send_message(self, entity, message, max_retries=3):
        for attempt in range(max_retries):
            try:
                await self.simulate_typing(entity)
                await self.client.send_message(entity, message)
                self.consecutive_failures = 0
                return True

            except FloodWaitError as e:
                print(f"⏳ Flood wait: {e.seconds} сек")
                await asyncio.sleep(e.seconds)
                continue

            except PeerFloodError:
                print(f"❌ Peer Flood Error (Временный бан)")
                if await self.enhanced_spam_check():
                    self.consecutive_failures += 1
                    if self.consecutive_failures >= self.max_consecutive_failures:
                        return False
                    await asyncio.sleep(30)
                    continue
                return False

            except Exception as e:
                error_msg = str(e)
                if "ALLOW_PAYMENT_REQUIRED" in error_msg:
                    print("❌ Требуется верификация (пропуск)")
                    return False
                
                print(f"❌ Ошибка отправки: {e}")
                
                if "A wait of" in error_msg:
                    wait_match = re.search(r'A wait of (\d+) seconds', error_msg)
                    if wait_match:
                        await asyncio.sleep(int(wait_match.group(1)))
                        continue
                
                if attempt < max_retries - 1:
                    await asyncio.sleep((attempt + 1) * 5)
                    continue
                return False
        return False

    async def run_campaign(self, usernames, templates, use_forward=False, forward_count=0):
        print("\n🚀 ЗАПУСК РАССЫЛКИ")
        print("=" * 50)

        saved_messages = []
        if use_forward:
            print("📥 Загружаю сообщения из Избранного...")
            async for msg in self.client.iter_messages('me', limit=forward_count):
                saved_messages.append(msg)
            if not saved_messages:
                print("⚠️ Не удалось загрузить сообщения из Избранного")

        if not await self.enhanced_spam_check():
            print("💥 Аккаунт ограничен! Рассылка невозможна.")
            return

        valid_usernames = []
        print("\n🔍 Проверка юзернеймов...")
        for username in usernames:
            try:
                if username == 'me':
                    valid_usernames.append('me')
                    continue
                await self.client.get_entity(username)
                valid_usernames.append(username)
                print(f"✅ {username}")
            except:
                print(f"❌ {username} (не найден)")
            await asyncio.sleep(1)

        if not valid_usernames:
            print("❌ Нет валидных получателей")
            return

        print(f"\n🔥 Начинаю рассылку по {len(valid_usernames)} пользователям")
        
        for i, username in enumerate(valid_usernames, 1):
            self.user_counter += 1
            print(f"\n📍 [{i}/{len(valid_usernames)}] {username}")

            # Выбор шаблона
            if len(templates) > 1:
                template_name = random.choice(list(templates.keys()))
            else:
                template_name = list(templates.keys())[0]
            
            messages = templates[template_name]
            print(f"   📝 Шаблон: {template_name}")

            # Проверка спам-блока по интервалу
            check_interval = int(self.delays.get('spam_check_interval', 7))
            if self.user_counter % check_interval == 0:
                if not await self.enhanced_spam_check():
                    print("💥 БАН! Остановка.")
                    break

            # Отправка сообщений
            user_success = True
            entity = await self.client.get_entity(username)
            
            for msg in messages:
                if await self.safe_send_message(entity, msg):
                    self.sent_count += 1
                    print(f"   ✅ Сообщение отправлено")
                else:
                    user_success = False
                    print(f"   ❌ Не удалось отправить")
                    break
                
                delay = self.parse_delay_input(self.delays.get('between_messages', 5))
                await asyncio.sleep(delay)

            # Пересылка (если включена и сообщения отправлены успешно)
            if use_forward and user_success and saved_messages:
                print(f"   🔄 Пересылка {len(saved_messages)} сообщений...")
                await asyncio.sleep(self.parse_delay_input(self.delays.get('between_messages', 5)))
                
                for fwd_msg in saved_messages:
                    try:
                        await self.client.forward_messages(entity, fwd_msg)
                        self.forward_count += 1
                        print("   ✅ Переслано")
                        await asyncio.sleep(self.parse_delay_input(self.delays.get('between_messages', 5)))
                    except Exception as e:
                        print(f"   ❌ Ошибка пересылки: {e}")

            if not user_success:
                self.failed_count += 1
                if self.consecutive_failures >= 2:
                    if not await self.enhanced_spam_check():
                        break

            # Задержка между пользователями
            if i < len(valid_usernames):
                delay = self.parse_delay_input(self.delays.get('between_users', 15))
                print(f"⏳ Ожидание {delay} сек...")
                await asyncio.sleep(delay)

        print("\n📊 Рассылка завершена!")
        print(f"✅ Отправлено: {self.sent_count}")
        print(f"🔄 Переслано: {self.forward_count}")
        print(f"❌ Ошибок: {self.failed_count}")
