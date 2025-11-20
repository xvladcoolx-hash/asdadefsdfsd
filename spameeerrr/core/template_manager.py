from typing import List, Dict
from .config import ConfigManager

class TemplateManager:
    def __init__(self, config_manager: ConfigManager):
        self.config_mgr = config_manager

    def create_template(self):
        print("\n📝 СОЗДАНИЕ НОВОГО ШАБЛОНА")
        print("=" * 40)
        
        name = input("Название шаблона: ").strip()
        if not name:
            print("❌ Название не может быть пустым!")
            return

        if name in self.config_mgr.get_templates():
            print("❌ Шаблон с таким именем уже существует!")
            return

        print("Введите сообщения для шаблона (введите 'END' на новой строке для завершения):")
        messages = []
        while True:
            line = input("> ").strip()
            if line == 'END':
                break
            if line:
                messages.append(line)
        
        if not messages:
            print("❌ Шаблон не может быть пустым!")
            return

        self.config_mgr.add_template(name, messages)
        print(f"✅ Шаблон '{name}' сохранен ({len(messages)} сообщений)!")

    def list_templates(self):
        templates = self.config_mgr.get_templates()
        print("\n📚 СПИСОК ШАБЛОНОВ")
        print("=" * 40)
        if not templates:
            print("   (Нет шаблонов)")
        
        for i, (name, msgs) in enumerate(templates.items(), 1):
            print(f"{i}. {name} ({len(msgs)} сообщений)")

    def delete_template(self):
        self.list_templates()
        templates = self.config_mgr.get_templates()
        if not templates:
            return

        name = input("\nВведите название шаблона для удаления: ").strip()
        if name in templates:
            self.config_mgr.remove_template(name)
            print(f"✅ Шаблон '{name}' удален!")
        else:
            print("❌ Шаблон не найден!")

    def select_template(self) -> Dict[str, List[str]]:
        templates = self.config_mgr.get_templates()
        if not templates:
            print("❌ Нет доступных шаблонов! Создайте сначала шаблон.")
            return {}

        print("\n🎯 ВЫБОР РЕЖИМА РАССЫЛКИ")
        print("1. Использовать один конкретный шаблон")
        print("2. Случайный шаблон для каждого пользователя (Ротация)")
        
        choice = input("Ваш выбор (1/2): ").strip()
        
        if choice == "2":
            return templates
        else:
            self.list_templates()
            name = input("\nВведите название шаблона: ").strip()
            if name in templates:
                return {name: templates[name]}
            else:
                print("❌ Шаблон не найден!")
                return {}
