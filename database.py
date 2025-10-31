import json
import os
from datetime import datetime


class Database:
    """Oddiy JSON-based ma'lumotlar bazasi"""

    def __init__(self, db_file='users.json'):
        self.db_file = db_file
        self.users = self._load_db()

    def _load_db(self):
        """Ma'lumotlar bazasini yuklash"""
        if os.path.exists(self.db_file):
            try:
                with open(self.db_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Database load error: {e}")
                return {}
        return {}

    def _save_db(self):
        """Ma'lumotlar bazasini saqlash"""
        try:
            with open(self.db_file, 'w', encoding='utf-8') as f:
                json.dump(self.users, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Database save error: {e}")

    def add_user(self, user_id: int, username: str):
        """Yangi foydalanuvchi qo'shish"""
        user_id_str = str(user_id)

        if user_id_str not in self.users:
            self.users[user_id_str] = {
                'user_id': user_id,
                'username': username,
                'language': None,
                'knowledge_checked': False,
                'subscription_checked': False,
                'blocked': False,
                'uploads_count': 0,
                'created_at': datetime.now().isoformat(),
                'last_active': datetime.now().isoformat()
            }
            self._save_db()

    def get_user(self, user_id: int):
        """Foydalanuvchi ma'lumotlarini olish"""
        user_id_str = str(user_id)

        if user_id_str in self.users:
            # Last active yangilash
            self.users[user_id_str]['last_active'] = datetime.now().isoformat()
            self._save_db()
            return self.users[user_id_str]
        return None

    def update_user(self, user_id: int, data: dict):
        """Foydalanuvchi ma'lumotlarini yangilash"""
        user_id_str = str(user_id)

        if user_id_str in self.users:
            self.users[user_id_str].update(data)
            self.users[user_id_str]['last_active'] = datetime.now().isoformat()
            self._save_db()
            return True
        return False

    def increment_user_uploads(self, user_id: int):
        """Foydalanuvchi yuklash sonini oshirish"""
        user_id_str = str(user_id)

        if user_id_str in self.users:
            self.users[user_id_str]['uploads_count'] = self.users[user_id_str].get('uploads_count', 0) + 1
            self.users[user_id_str]['last_active'] = datetime.now().isoformat()
            self._save_db()

    def is_blocked(self, user_id: int) -> bool:
        """Foydalanuvchi bloklangan yoki yo'qligini tekshirish"""
        user = self.get_user(user_id)
        return user.get('blocked', False) if user else False

    def get_all_users(self):
        """Barcha foydalanuvchilar"""
        return self.users

    def get_statistics(self):
        """Statistika"""
        total_users = len(self.users)
        active_users = sum(1 for u in self.users.values() if not u.get('blocked', False))
        blocked_users = sum(1 for u in self.users.values() if u.get('blocked', False))
        total_uploads = sum(u.get('uploads_count', 0) for u in self.users.values())

        return {
            'total_users': total_users,
            'active_users': active_users,
            'blocked_users': blocked_users,
            'total_uploads': total_uploads
        }