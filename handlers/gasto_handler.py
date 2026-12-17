import telebot

from services.categorizer_service import categorizar_com_aprendizado

gastos_pendentes = {}

def criar_botoes_categoria(id_pendente):
    teclado = telebot.types.InlineKeyboardMarkup()

    teclado.add(
        telebot.types.InlineKeyboardButton(
            "Aceitar sugestão",
            callback_data=f"aceitar:{id_pendente}"
        ),
        telebot.types.InlineKeyboardButton(
            "Manter original",
            callback_data=f"original:{id_pendente}"
        )
    )
    return teclado

def registrar_gasto_handlers(bot, gastos_service):
    @bot.callback_query_handler(
    func=lambda call: call.data.startswith(("aceitar:", "original:"))
    )
    def confirmar_categoria(call):
        try:
            acao, id_pendente = call.data.split(":", 1)
            gasto = gastos_pendentes.get(id_pendente)

            if gasto is None:
                bot.answer_callback_query(
                    call.id,
                    "Este gasto não está mais pendente."
                )
                return

            if acao == "aceitar":
                categoria = gasto["categoria_sugerida"]
            else:
                categoria = gasto["categoria_original"]

            data = {
                "descricao": gasto["descricao"],
                "valor": gasto["valor"],
                "categoria": categoria
            }

            resultado = gastos_service.registrar_gasto(call.message.chat.id,data)

            if isinstance(resultado, tuple):
                resposta, status = resultado
                bot.send_message(
                    call.message.chat.id,
                    resposta.get("error", f"Erro ao registrar (HTTP {status}).")
                )
                return

            if "error" in resultado:
                bot.answer_callback_query(call.id, "Erro ao registrar.")
                bot.send_message(
                    call.message.chat.id,
                    resultado["error"]
                )
                return

            gastos_pendentes.pop(id_pendente, None)

            bot.answer_callback_query(call.id, "Categoria confirmada!")
            bot.edit_message_reply_markup(
                call.message.chat.id,
                call.message.message_id,
                reply_markup=None
            )
            bot.send_message(
                call.message.chat.id,
                f"Gasto registrado em {categoria}!"
            )

        except Exception as erro:
            print(f"Erro ao confirmar categoria: {erro}")
            bot.answer_callback_query(
                call.id,
                "Ocorreu um erro ao processar sua escolha."
            )
    @bot.message_handler(func=lambda message: True)
    def registrar_gasto_texto(message):
        ligacoes = ["da", "de", "do", "das", "dos", "em", "por"]

        texto = message.text
        palavras = texto.split()
    
        valor_final = palavras[-1]

        if len(palavras) >= 2 and palavras[-2] in ligacoes:
            resto_palavra = palavras[:-2]
        else:
            resto_palavra = palavras[:-1]

        descricao = " ".join(resto_palavra).lstrip("/")

        try:
            valor_limpo = (
                valor_final
                .replace("R$", "")
                .replace(" ", "")
            )

            if "," in valor_limpo:
                # Formato brasileiro: 700.000,50
                valor_limpo = (
                    valor_limpo
                    .replace(".", "")
                    .replace(",", ".")
                )
            elif "." in valor_limpo:
                # Ponto como separador de milhar: 700.000
                partes_valor = valor_limpo.split(".")

                if (
                    len(partes_valor) > 1
                    and all(len(parte) == 3 for parte in partes_valor[1:])
                ):
                    valor_limpo = "".join(partes_valor)

            valor = float(valor_limpo)

            if valor <= 0:
                bot.reply_to(
                    message,
                    "O valor precisa ser maior que zero, por favor tente novamente."
                )
                return

        except ValueError:
            bot.reply_to(
                message,
                "Não consegui entender o valor. Escreva o valor no final da frase."
            )
            return


        
        data = {
            "descricao": descricao,
            "valor": valor
        }

        classificacao = categorizar_com_aprendizado(descricao)

        if classificacao["status"] == "confirmar":
            id_pendente = f"{message.chat.id}:{message.message_id}"

            gastos_pendentes[id_pendente] = {
                "descricao": descricao,
                "valor": valor,
                "categoria_original": classificacao["categoria_base"],
                "categoria_sugerida": classificacao["categoria_sugerida"]
            }

            texto = (
                f"🤔 Fiquei em dúvida sobre a categoria deste gasto.\n\n"
                f"Descrição: {descricao}\n"
                f"Valor: R$ {valor:.2f}\n\n"
                f"Categoria original: {classificacao['categoria_base']}\n"
                f"Sugestão baseada em correção anterior: "
                f"{classificacao['categoria_sugerida']}\n\n"
                "Qual categoria você prefere?"
            )

            bot.reply_to(message, texto, reply_markup=criar_botoes_categoria(id_pendente))
            return

        data["categoria"] = classificacao["categoria"]

        resultado = gastos_service.registrar_gasto(message.chat.id, data)

        if isinstance(resultado, tuple):
            resposta, status = resultado
            bot.reply_to(
                message,
                resposta.get("error", f"Erro ao registrar o gasto ({status}).")
            )
        elif "error" in resultado:
            bot.reply_to(
                message,
                f"Ops, ocorreu um erro ao registrar o gasto: {resultado['error']}"
            )
        else:
            bot.reply_to(
                message,
                f"Informação salva com sucesso!\n"
                f"Categoria: {classificacao['categoria']}"
            )