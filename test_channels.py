import os
import asyncio
from telegram import Bot
from dotenv import load_dotenv

load_dotenv()


async def test_channels():
    token = os.getenv('BOT_TOKEN')
    bot = Bot(token)

    channels = {
        'BACKUP_CHANNEL_1': os.getenv('BACKUP_CHANNEL_1'),
        'BACKUP_CHANNEL_2': os.getenv('BACKUP_CHANNEL_2'),
        'PROOF_CHANNEL': os.getenv('PROOF_CHANNEL'),
        'FORWARD_CHANNEL': os.getenv('FORWARD_CHANNEL'),
    }

    print("🔍 Testing channels...\n")

    for name, channel_id in channels.items():
        if not channel_id:
            print(f"❌ {name}: Not configured in .env")
            continue

        try:
            chat = await bot.get_chat(channel_id)
            print(f"✅ {name}")
            print(f"   ID: {channel_id}")
            print(f"   Title: {chat.title}")
            print(f"   Type: {chat.type}\n")

            # Test message yuborish
            test_msg = await bot.send_message(
                chat_id=channel_id,
                text=f"✅ Bot test: {name} is working!"
            )
            print(f"   📤 Test message sent: {test_msg.message_id}\n")

        except Exception as e:
            print(f"❌ {name}: ERROR")
            print(f"   ID: {channel_id}")
            print(f"   Error: {str(e)}\n")


if __name__ == '__main__':
    asyncio.run(test_channels())