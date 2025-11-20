import os
import asyncio
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError, PhoneCodeInvalidError
from .config import ConfigManager

class AccountManager:
    def __init__(self, config_manager: ConfigManager):
        self.config_mgr = config_manager
        self.sessions_dir = os.path.join(self.config_mgr.data_dir, "sessions")

    async def add_account(self):
        print("\n➕ ДОБАВЛЕНИЕ НОВОГО АККАУНТА")
        print("=" * 40)
        print("⚠️  Вам понадобятся API ID и API Hash от my.telegram.org")
        
        try:
            api_id = input("🔹 Введите API ID: ").strip()
            if not api_id.isdigit():
                print("❌ API ID должен быть числом!")
                return False
            api_id = int(api_id)
            
            api_hash = input("🔹 Введите API Hash: ").strip()
            phone = input("📱 Введите номер телефона (+7...): ").strip()
            
            account_name = input("👤 Придумайте имя для этого аккаунта: ").strip()
            if not account_name:
                account_name = phone

            # Проверка на дубликаты
            if self.config_mgr.get_account(account_name):
                print("❌ Аккаунт с таким именем уже существует!")
                return False

            session_path = os.path.join(self.sessions_dir, f"session_{phone}")
            
            print(f"\n🔄 Подключаюсь к Telegram...")
            client = TelegramClient(session_path, api_id, api_hash)
            await client.connect()

            if not await client.is_user_authorized():
                try:
                    await client.send_code_request(phone)
                    print("✅ Код отправлен!")
                    
                    code = input("📩 Введите код из Telegram: ").strip()
                    try:
                        await client.sign_in(phone=phone, code=code)
                    except SessionPasswordNeededError:
                        password = input("🔐 Введите облачный пароль (2FA): ").strip()
                        await client.sign_in(password=password)
                except Exception as e:
                    print(f"❌ Ошибка авторизации: {e}")
                    await client.disconnect()
                    return False

            me = await client.get_me()
            print(f"✅ Успешный вход как: {me.first_name} (@{me.username})")
            await client.disconnect()

            # Сохраняем в конфиг
            self.config_mgr.add_account(account_name, api_id, api_hash, phone)
            
            # Если это первый аккаунт, делаем его активным
            if not self.config_mgr.get_active_account():
                self.config_mgr.set_active_account(account_name)
                
            print(f"🎉 Аккаунт '{account_name}' успешно добавлен!")
            return True

        except Exception as e:
            print(f"❌ Ошибка при добавлении аккаунта: {e}")
            return False

    def list_accounts(self):
        accounts = self.config_mgr.get_accounts()
        active = self.config_mgr.get_active_account()
        active_name = active['name'] if active else None

        print("\n👥 СПИСОК АККАУНТОВ")
        print("=" * 40)
        if not accounts:
            print("   (Нет добавленных аккаунтов)")
        
        for i, acc in enumerate(accounts, 1):
            status = "✅ АКТИВЕН" if acc['name'] == active_name else ""
            print(f"{i}. {acc['name']} ({acc['phone']}) {status}")

    def switch_account(self):
        self.list_accounts()
        accounts = self.config_mgr.get_accounts()
        if not accounts:
            return

        try:
            choice = int(input("\nВыберите номер аккаунта для переключения: ").strip())
            if 1 <= choice <= len(accounts):
                selected = accounts[choice - 1]
                self.config_mgr.set_active_account(selected['name'])
                print(f"✅ Переключено на аккаунт: {selected['name']}")
            else:
                print("❌ Неверный номер!")
        except ValueError:
            print("❌ Введите число!")

    async def get_active_client(self):
        active = self.config_mgr.get_active_account()
        if not active:
            return None
        
        session_path = os.path.join(self.sessions_dir, f"session_{active['phone']}")
        client = TelegramClient(session_path, active['api_id'], active['api_hash'])
        await client.connect()
        return client
