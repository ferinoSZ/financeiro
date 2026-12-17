def registrar_correcao_handlers(bot, gastos_service):

    @bot.message_handler(commands=['corrigir'])
    def corrigir_categoria_comando(message):
        try:
            partes = message.text.split(maxsplit=2)

            if len(partes) < 3:
                bot.reply_to(
                    message,
                    "Use o formato:\n/corrigir ID Nova Categoria\n\n"
                    "Exemplo: /corrigir 42 Alimentação"
                )
                return

            try:
                id_gasto = int(partes[1])
            except ValueError:
                bot.reply_to(message, "O ID precisa ser um número inteiro.")
                return

            nova_categoria = partes[2].strip()

            resultado = gastos_service.corrigir_categoria(
                message.chat.id,
                id_gasto,
                nova_categoria
            )

            if isinstance(resultado, tuple):
                resposta, status = resultado
                bot.reply_to(message, resposta.get("error", "Ocorreu um erro."))
                return

            if "error" in resultado:
                bot.reply_to(message, resultado["error"])
                return

            bot.reply_to(message, resultado["message"])

        except Exception as erro:
            bot.reply_to(message, f"Ih, deu erro ao corrigir: {erro}")