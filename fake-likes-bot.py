import telebot
import requests
import time
from datetime import datetime, timedelta

BOT_TOKEN = ''
bot = telebot.TeleBot(BOT_TOKEN)

API_URL = 'http://127.0.0.1:5002/info?uid={uid}&server_name=IND'
ALLOWED_GROUPS = [-1002420565722]  # Your group ID

# Admin configuration
ADMIN_ID = 7132001605  # Replace with your Telegram user ID

# VIP storage (consider using a database for persistence)
VIP_USERS = {
    7132001605: True,  # Example VIP user
}

# Cooldown tracking
user_cooldowns = {}

def is_allowed_group(chat_id):
    return chat_id in ALLOWED_GROUPS

def is_vip_user(user_id):
    return user_id in VIP_USERS

def handle_unauthorized(message):
    bot.reply_to(message,
        "❌ UNAUTHORIZED GROUP\n"
        "This bot is restricted.\n\n"
        "To use it here, get permission from @guild_glory")

def check_cooldown(user_id):
    if is_vip_user(user_id):
        return True  # VIP users have no cooldown
    
    if user_id in user_cooldowns:
        last_used = user_cooldowns[user_id]
        if datetime.now() - last_used < timedelta(hours=24):
            remaining = (last_used + timedelta(hours=24)) - datetime.now()
            hours = remaining.seconds // 3600
            minutes = (remaining.seconds % 3600) // 60
            return f"⏳ Please wait {hours}h {minutes}m before using this command again.\n\n💎 Become VIP: Contact @STRIKERxYASH"
    
    user_cooldowns[user_id] = datetime.now()
    return True

# VIP Management Commands
@bot.message_handler(commands=['addvip'])
def add_vip_user(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "❌ This command is for admin only!")
        return

    try:
        user_id = int(message.text.split()[1])
        VIP_USERS[user_id] = True
        with open('vip_users.txt', 'a') as f:
            f.write(f"{user_id}\n")
        bot.reply_to(message, f"✅ User {user_id} has been added to VIP list!")
    except (IndexError, ValueError):
        bot.reply_to(message, "Usage: /addvip <user_id>")
    except Exception as e:
        bot.reply_to(message, f"Error: {str(e)}")

@bot.message_handler(commands=['removevip'])
def remove_vip_user(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "❌ This command is for admin only!")
        return

    try:
        user_id = int(message.text.split()[1])
        if user_id in VIP_USERS:
            del VIP_USERS[user_id]
            bot.reply_to(message, f"✅ User {user_id} has been removed from VIP list!")
        else:
            bot.reply_to(message, "❌ This user is not in VIP list")
    except (IndexError, ValueError):
        bot.reply_to(message, "Usage: /removevip <user_id>")

@bot.message_handler(commands=['listvip'])
def list_vip_users(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "❌ This command is for admin only!")
        return

    if not VIP_USERS:
        bot.reply_to(message, "❌ No VIP users found")
    else:
        vip_list = "\n".join([f"👉 {user_id}" for user_id in VIP_USERS])
        bot.reply_to(message, f"💎 VIP Users List:\n{vip_list}")

# Main Like Command
@bot.message_handler(commands=['like'])
def send_like(message):
    if not is_allowed_group(message.chat.id):
        handle_unauthorized(message)
        return

    user_id = message.from_user.id
    cooldown_check = check_cooldown(user_id)
    if cooldown_check != True:
        bot.reply_to(message, cooldown_check)
        return

    args = message.text.split()
    if len(args) != 2:
        bot.reply_to(message, "Usage: /like <UID>")
        return

    uid = args[1]
    wait_msg = bot.reply_to(message, "🚀 Fetching Free Fire likes...\nPlease wait...")

    try:
        response = requests.get(API_URL.format(uid=uid))
        if response.status_code == 200:
            data = response.json()
            basic_info = data.get("basicInfo", {})
            uid = basic_info.get("accountId", "N/A")
            nickname = basic_info.get("nickname", "N/A")
            region = basic_info.get("region", "N/A")
            level = basic_info.get("level", "N/A")
            like_count = basic_info.get("liked", 0)
            increased_count = like_count + 200
            vip_badge = " 💎" if is_vip_user(user_id) else ""

            msg_txt = (
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"<b>👤 Player Details:</b>\n"
                f"🔹 <b>UID:</b> <code>{uid}</code>\n"
                f"🔹 <b>Nickname:</b> <code>{nickname}</code>\n"
                f"🔹 <b>Region:</b> <code>{region}</code>\n"
                f"🔹 <b>Level:</b> <code>{level}</code>\n\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"<b>📊 Like Details:</b>\n"
                f"🔸 <b>Likes Before Request:</b> <code>{like_count}</code>\n"
                f"🔸 <b>Likes Given by Bot:</b> <code>500</code>\n"
                f"🔸 <b>Likes After Request:</b> <code>{increased_count}</code>\n\n"
                f"🔸 <b>Total Likes Now:</b> <code>{increased_count}</code>\n\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"👑 OWNER: @guild_glory\n\n"
                f"<i>Normal users get 1 request/day. Buy VIP from @guild_glory for more 🔥</i>"
            )

            if not is_vip_user(user_id):
                msg_txt += "\n⏳ Next use in 24 hours\n💎 Get VIP: @guild_glory"
            else:
                msg_txt += "\n💎 VIP: No cooldown"

            bot.edit_message_text(msg_txt, message.chat.id, wait_msg.message_id, parse_mode="HTML")
        else:
            bot.edit_message_text(f"⚠️ Error: API returned status {response.status_code}", message.chat.id, wait_msg.message_id)
    except Exception as e:
        bot.edit_message_text(f"❌ Error: {str(e)}", message.chat.id, wait_msg.message_id)

print("Bot is running...")
bot.infinity_polling()