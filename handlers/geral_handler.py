def registrar_geral_handlers(bot):
    @bot.message_handler(commands=['ola'])
    def saudacao(message):
        nome = message.from_user.first_name
        bot.reply_to(message, f"Olá, {nome}! Seja bem-vindo!")