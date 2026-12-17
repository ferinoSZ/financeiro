import telebot
import os
from dotenv import load_dotenv

from services.gastos_service import GastoService
from handlers import registrar_handlers


load_dotenv()

token = os.getenv("token_telegram")
bot = telebot.TeleBot(token)

gastos_service = GastoService()
registrar_handlers(bot, gastos_service)

print("Bot iniciado com sucesso!!!")
bot.infinity_polling()