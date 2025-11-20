import json
import os
from typing import Dict, List, Optional

class ConfigManager:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self.config_path = os.path.join(data_dir, "config.json")
        self.accounts_path = os.path.join(data_dir, "accounts.json")
        self.templates_path = os.path.join(data_dir, "templates.json")
        
        self._ensure_data_dir()
        self.config = self._load_json(self.config_path, {"active_account": None, "delays": {
            'between_messages': "5",
            'between_users': "15",
            'spam_check_interval': 7,
            'typing_duration': "1-2"
        }})
        self.accounts = self._load_json(self.accounts_path, [])
        self.templates = self._load_json(self.templates_path, {})

    def _ensure_data_dir(self):
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

    def _load_json(self, path: str, default_value):
        if not os.path.exists(path):
            self._save_json(path, default_value)
            return default_value
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return default_value

    def _save_json(self, path: str, data):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    def save_config(self):
        self._save_json(self.config_path, self.config)

    def save_accounts(self):
        self._save_json(self.accounts_path, self.accounts)

    def save_templates(self):
        self._save_json(self.templates_path, self.templates)

    # Account Methods
    def add_account(self, name: str, api_id: int, api_hash: str, phone: str):
        self.accounts.append({
            "name": name,
            "api_id": api_id,
            "api_hash": api_hash,
            "phone": phone,
            "session_file": f"session_{phone}"
        })
        self.save_accounts()

    def get_accounts(self) -> List[Dict]:
        return self.accounts

    def get_account(self, name: str) -> Optional[Dict]:
        for acc in self.accounts:
            if acc["name"] == name:
                return acc
        return None

    def remove_account(self, name: str):
        self.accounts = [acc for acc in self.accounts if acc["name"] != name]
        self.save_accounts()
        # Also reset active account if it was the deleted one
        if self.config.get("active_account") == name:
            self.config["active_account"] = None
            self.save_config()

    def set_active_account(self, name: str):
        self.config["active_account"] = name
        self.save_config()

    def get_active_account(self) -> Optional[Dict]:
        active_name = self.config.get("active_account")
        if not active_name:
            return None
        return self.get_account(active_name)

    # Template Methods
    def add_template(self, name: str, messages: List[str]):
        self.templates[name] = messages
        self.save_templates()

    def get_templates(self) -> Dict[str, List[str]]:
        return self.templates

    def remove_template(self, name: str):
        if name in self.templates:
            del self.templates[name]
            self.save_templates()

    # Delay Settings
    def update_delays(self, delays: Dict):
        self.config["delays"] = delays
        self.save_config()
    
    def get_delays(self) -> Dict:
        return self.config.get("delays", {})
