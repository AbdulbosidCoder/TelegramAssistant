from data.config import ADMINS


async def start():
    from loader import bot
    for i in ADMINS:
        try:
            await bot.send_message(chat_id=i, text="Bot faollashdi!")
        except:
            pass


async def shutdown():
    from loader import bot
    for i in ADMINS:
        try:
            await bot.send_message(chat_id=i, text="Bot to'xtadi!")
        except:
            pass