import telebot
import os
from dotenv import load_dotenv
from servicos import gastos_servicos
from servicos.categorizador import (
    categorizar_com_aprendizado,
)

load_dotenv()

token = os.getenv("token_telegram")
bot = telebot.TeleBot(token)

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
            "chat_id": call.message.chat.id,
            "descricao": gasto["descricao"],
            "valor": gasto["valor"],
            "categoria": categoria
        }

        resultado = gastos_servicos.registrar_gasto(data)

        if isinstance(resultado, tuple):
            resposta, status = resultado
            bot.answer_callback_query(call.id, "Não foi possível registrar.")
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


@bot.message_handler(commands=['pesquisar', 'buscar'])
def comando_pesquisa(message):
    try:
        partes = message.text.split()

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

        resultados = gastos_servicos.buscar_gastos(message.chat.id, filtros)

        if not resultados:
            bot.reply_to(message, f" Nenhum lançamento para {termo}")
            return

        mensagem_final = f"🔍 *Resultados da busca por {termo}:*\n\n"
        for item in resultados:
            detalhe = "🟢" if item['tipo'] == 'ENTRADA' else "🔴"
            valor_americano = f"{item['valor']:,.2f}"
            valor_formatado = valor_americano.replace(".", "X").replace(",", ".").replace("X", ",")
            data_str = item['dia'].strftime('%d/%m/%Y') if item['dia'] else "S/D"

            mensagem_final += f"{detalhe} *{item['descricao']}* - R$ {valor_formatado} ({item['categoria']}) em {data_str}\n"
        bot.reply_to(message, mensagem_final, parse_mode="Markdown")

    except Exception as e:
        bot.reply_to(message, f" Erro ao realizar a busca: {str(e)}")

@bot.message_handler(commands=['historico'])
def pegar_historico(message):
    try:
        texto = message.text
        palavras = texto.split()
        categoria_filtrada = None

        if len(palavras) > 1:
            categoria_filtrada = palavras[1]
        dados = gastos_servicos.obter_historico(message.chat.id,categoria_filtrada)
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

        resultado = gastos_servicos.corrigir_categoria(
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


@bot.message_handler(commands=['ola'])
def saudacao(message):
    nome = message.from_user.first_name
    bot.reply_to(message, f"Olá, {nome}! Seja bem-vindo!")

@bot.message_handler(func=lambda message: True)
def ecoar_texto(message):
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
        "valor": valor,
        "chat_id": message.chat.id
    }

    # Analisa a descrição usando as correções anteriores
    classificacao = categorizar_com_aprendizado(descricao)

    # Se houver dúvida, aguarda sua confirmação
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

        bot.reply_to(
            message,
            texto,
            reply_markup=criar_botoes_categoria(id_pendente)
        )
        return

    data["categoria"] = classificacao["categoria"]

    resultado = gastos_servicos.registrar_gasto(data)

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


print("Bot treinado com sucesso!!")
bot.infinity_polling()