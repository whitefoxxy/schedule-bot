import os
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# Telegram
# ============================================================
BOT_TOKEN = os.getenv("BOT_TOKEN")

# Куда шлём САМО РАСПИСАНИЕ (картинку)
SCHEDULE_CHAT_IDS = [
    -1001234567890,  # группа
    123456789,       # личный чат
]

# Куда шлём ТОЛЬКО предупреждения о проблемах
ALERT_CHAT_ID = -1009876543210

# Все чаты для алертов (картинка не идёт в ALERT_CHAT_ID)
ALL_ALERT_CHATS = SCHEDULE_CHAT_IDS + [ALERT_CHAT_ID]

# ============================================================
# API
# ============================================================
API_URL = os.getenv("API_URL", "https://gbrla.ru/api/get-od-schedule-month")
REGION = os.getenv("REGION", "SPB")
USER_ID = os.getenv("USER_ID", "7971436598")

# ============================================================
# Бизнес-логика
# ============================================================
# Обязательные смены: если хотя бы одна пуста — день считается незаполненным
REQUIRED_SHIFTS = ["Дневная_1", "Дневная_2", "Ночная_1", "Ночная_2"]

# После этого часа (локального) отправляем, даже если смены не заполнены
DEADLINE_HOUR = 9

# ============================================================
# State
# ============================================================
STATE_DIR = os.getenv("STATE_DIR", "/var/lib/schedule-bot")
STATE_FILE = os.path.join(STATE_DIR, "last_sent.json")

# ============================================================
# Шрифты (Linux: apt install fonts-dejavu)
# ============================================================
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
