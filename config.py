import os
from dotenv import load_dotenv

load_dotenv()

# Bot token
BOT_TOKEN = os.getenv('BOT_TOKEN')

# Kanallar
BACKUP_CHANNEL_1 = os.getenv('BACKUP_CHANNEL_1', '')
BACKUP_CHANNEL_2 = os.getenv('BACKUP_CHANNEL_2', '')
PROOF_CHANNEL = os.getenv('PROOF_CHANNEL', '')
FORWARD_CHANNEL = os.getenv('FORWARD_CHANNEL', '')
BACKUP_CHANNEL_1_LINK = os.getenv('BACKUP_CHANNEL_1_LINK')
BACKUP_CHANNEL_2_LINK = os.getenv('BACKUP_CHANNEL_2_LINK')

# Admin
ADMIN_ID = int(os.getenv('ADMIN_ID', '0'))

# Ma'lumotlar bazasi
DATABASE_FILE = os.getenv('DATABASE_FILE', 'users.json')