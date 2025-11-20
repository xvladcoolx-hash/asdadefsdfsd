import asyncio
import os
import sys
from core.config import ConfigManager
from core.account_manager import AccountManager
from core.template_manager import TemplateManager
from core.spammer import SpammerEngine

async def main():
    print("🚀 ULTIMATE SPAMMER V4.0 (REFACTORED)")
    print("Загрузка конфигурации...")
    
    config_mgr = ConfigManager()
    account_mgr = AccountManager(config_mgr)
    template_mgr = TemplateManager(config_mgr)

    while True:
        active_account = config_mgr.get_active_account()
        active_name = active_account['name'] if active_account else "НЕ ВЫБРАН"
        
        print(f"\n=== ГЛАВНОЕ МЕНЮ ===")
        print(f"👤 Активный аккаунт: {active_name}")
        print("1. 🚀 Начать рассылку")
        print("2. 👥 Управление аккаунтами")
        print("3. 📝 Управление шаблонами")
        print("4. ⚙️ Настройки задержек")
        print("5. 🚪 Выход")
        
        choice = input("\nВаш выбор: ").strip()

        if choice == "1":
            if not active_account:
                print("❌ Сначала выберите или добавьте аккаунт!")
                continue
            
            client = await account_mgr.get_active_client()
            if not client:
                print("❌ Не удалось подключиться к аккаунту!")
                continue

            # Загрузка юзернеймов
            print("\n📋 Введите путь к файлу с юзернеймами или перечислите их через запятую:")
            user_input = input("> ").strip()
            usernames = []
            
            if os.path.exists(user_input):
                with open(user_input, 'r', encoding='utf-8') as f:
                    usernames = [line.strip() for line in f if line.strip()]
            else:
                usernames = [u.strip() for u in user_input.split(',') if u.strip()]

            if not usernames:
                print("❌ Список получателей пуст!")
                await client.disconnect()
                continue

            # Выбор шаблонов
            templates = template_mgr.select_template()
            if not templates:
                await client.disconnect()
                continue

            # Настройка пересылки
            use_forward = input("Пересылать сообщения из Избранного? (y/n): ").lower() == 'y'
            forward_count = 0
            if use_forward:
                try:
                    forward_count = int(input("Сколько сообщений пересылать? (1-5): "))
                except:
                    forward_count = 1

            # Запуск
            engine = SpammerEngine(client, config_mgr)
            await engine.run_campaign(usernames, templates, use_forward, forward_count)
            await client.disconnect()

        elif choice == "2":
            print("\n1. Добавить аккаунт")
            print("2. Переключить аккаунт")
            print("3. Список аккаунтов")
            sub = input("Выбор: ").strip()
            if sub == "1":
                await account_mgr.add_account()
            elif sub == "2":
                account_mgr.switch_account()
            elif sub == "3":
                account_mgr.list_accounts()

        elif choice == "3":
            print("\n1. Создать шаблон")
            print("2. Удалить шаблон")
            print("3. Список шаблонов")
            sub = input("Выбор: ").strip()
            if sub == "1":
                template_mgr.create_template()
            elif sub == "2":
                template_mgr.delete_template()
            elif sub == "3":
                template_mgr.list_templates()

        elif choice == "4":
            delays = config_mgr.get_delays()
            print("\n⚙️ ТЕКУЩИЕ ЗАДЕРЖКИ:")
            for k, v in delays.items():
                print(f"  {k}: {v}")
            
            if input("\nИзменить? (y/n): ").lower() == 'y':
                print("Введите новые значения (Enter чтобы оставить текущее):")
                new_delays = delays.copy()
                for k in delays:
                    val = input(f"{k} [{delays[k]}]: ").strip()
                    if val:
                        new_delays[k] = val
                config_mgr.update_delays(new_delays)
                print("✅ Настройки сохранены!")

        elif choice == "5":
            print("👋 До свидания!")
            break

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Принудительная остановка")
