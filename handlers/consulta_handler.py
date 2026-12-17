def registrar_consulta_handlers(bot, gastos_service):
    @bot.message_handler(commands=['pesquisar', 'buscar'])
    def comando_pesquisa(message):
        try:
            partes = message.text.split(maxsplit=1)

            if len(partes) <=1:
                bot.reply_to(
                    message, 
                    "💡 *Como usar o comando pesquisar:*\n\n"
                    "• `/pesquisar Alimentacao` (busca por categoria)\n"
                    "• `/pesquisar SAIDA` ou `/pesquisar ENTRADA` (busca por tipo)",
                    parse_mode="Markdown"
                )
                return
            termo = partes[1]
            filtros = {}

            if termo.upper() in ["ENTRADA" , "SAIDA"]:
                filtros['tipo'] = termo.upper()
            else:
                filtros['categoria'] = termo

            resultados = gastos_service.buscar_gastos(message.chat.id, filtros)

            if not resultados:
                bot.reply_to(message, f" Nenhum lançamento para {termo}")
                return

            mensagem_final = f"🔍 *Resultados da busca por {termo}:*\n\n"
            for item in resultados:
                detalhe = "🟢" if item['tipo'] == 'ENTRADA' else "🔴"
                valor_americano = f"{item['valor']:,.2f}"
                valor_formatado = valor_americano.replace(".", "X").replace(",", ".").replace("X", ",")
                data_str = item['dia'].strftime('%d/%m/%Y') if item['dia'] else "S/D"

                mensagem_final += f"{detalhe} * {item['id']} {item['descricao']}* - R$ {valor_formatado} ({item['categoria']}) em {data_str}\n"
            bot.reply_to(message, mensagem_final, parse_mode="Markdown")

        except Exception as e:
            bot.reply_to(message, f" Erro ao realizar a busca: {str(e)}")

    @bot.message_handler(commands=['historico'])
    def pegar_historico(message):
        try:
            dados = gastos_service.obter_historico(message.chat.id)
            if not dados:
                bot.reply_to(message, "Não há nada no histórico, histórico vazio...!!!")
                return
            
            mensagem_final = "📊 **Últimos Lançamentos:**\n\n"
            for item in dados:
                detalhe = "🟢" if item['tipo'] == "ENTRADA" else "🔴"
                valor_americano = f"{item['valor']:,.2f}"
                valor_formatado = valor_americano.replace(".", "X").replace(",", ".").replace("X", ",")

                data_formatada = item['dia'].strftime('%d/%m/%Y') if item['dia'] else "S/D"
                mensagem_final += (
                    f"🆔 {item['id']} | {detalhe} *{item['descricao']}* - "
                    f"R$ {valor_formatado} "
                    f"({item['categoria']} em {data_formatada})\n\n"
                )
            bot.reply_to(message, mensagem_final, parse_mode="Markdown")

        except Exception as e:
            bot.reply_to(message, f"Ih, deu erro no Python: {str(e)}", parse_mode="Markdown")