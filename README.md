# Schedule Bot

Telegram-бот для автоматической рассылки рабочего расписания (ОД) в группу,
личный чат и alert-чат для контроля заполненности смен.

## 🎯 Логика работы

| Время                           | Режим   | Действие                                                                                        |
| ------------------------------- | ------- | ----------------------------------------------------------------------------------------------- |
| **22:00**                       | `check` | Проверяет заполненность смен на завтра. Если что-то пусто — шлёт предупреждение в 3 чата.       |
| **Каждые 30 мин (00:00–09:00)** | `send`  | Пытается отправить расписание на наступивший день. Если всё заполнено — шлёт картинку в 2 чата. |
| **С 09:00**                     | `send`  | Дедлайн. Отправляет принудительно, пустые смены помечаются `⚠ НЕ НАЗНАЧЕН`.                     |

После успешной доставки во все основные чаты дата фиксируется в state-файле,
повторно картинка не отправляется.

## 📦 Установка

### 1. Клонировать репозиторий

```bash
git clone https://github.com/whitefoxxy/schedule-bot.git
cd schedule-bot
```

### 2. Виртуальное окружение и зависимости

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Шрифты (для генерации картинок)

```bash
sudo apt install fonts-dejavu
```

### 4. Настройка

Скопируй `.env.example` → `.env` и заполни:

```bash
cp .env.example .env
nano .env
```

Обязательно укажи `BOT_TOKEN`. Остальные параметры можно задать в `config.py`.

### 5. State-директория

```bash
sudo mkdir -p /var/lib/schedule-bot
sudo chown $USER /var/lib/schedule-bot
```

Либо переопредели `STATE_DIR` в переменных окружения (например, на
`/opt/schedule-bot/state`).

## ⏰ Cron

```cron
# 22:00 — проверка смен на завтра
0 22 * * * cd /opt/schedule-bot && /opt/schedule-bot/venv/bin/python main.py --mode check >> /var/log/schedule-bot.log 2>&1

# Каждые 30 минут — попытка отправки
*/30 * * * * cd /opt/schedule-bot && /opt/schedule-bot/venv/bin/python main.py --mode send >> /var/log/schedule-bot.log 2>&1
```

## 🧪 Ручной запуск

```bash
# Проверить смены на завтра
python main.py --mode check

# Попробовать отправить расписание на сегодня
python main.py --mode send

# Принудительно отправить всем (игнорируя state)
python main.py --mode send --force

# Отправить на конкретный день
python main.py --mode send --date-offset 1
```

## 📁 Структура

```
schedule-bot/
├── main.py              # точка входа (по cron с --mode)
├── config.py            # токен, chat_id, URL API, бизнес-параметры
├── api_client.py        # запрос к API + проверка заполненности
├── image_generator.py   # генерация PNG через Pillow
├── state.py             # учёт отправленных картинок
├── requirements.txt
├── .env.example
└── .gitignore
```

## ⚙️ Настройки в `config.py`

| Параметр            | Описание                                                                  |
| ------------------- | ------------------------------------------------------------------------- |
| `SCHEDULE_CHAT_IDS` | Список chat_id, куда шлём картинку (группа + чат)                         |
| `ALERT_CHAT_ID`     | Chat_id для предупреждений о проблемах                                    |
| `REQUIRED_SHIFTS`   | Обязательные смены (если хоть одна пуста — день не считается заполненным) |
| `DEADLINE_HOUR`     | Час, после которого отправляем, даже если смены пусты                     |
| `REGION`, `USER_ID` | Параметры запроса к API                                                   |

## 🔐 Безопасность

- Токен бота хранится только в `.env` (в `.gitignore`).
- Не коммить `.env` в публичный репозиторий.
- При утечке токена — отозвать через @BotFather командой `/revoke`.
