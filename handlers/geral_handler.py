from services.categorizer_service import obter_categorias

def montar_mensagem_ajuda(nome):
    return f"""
    👋 *Olá, {nome}! Bem-vindo ao seu Assistente Financeiro.*

    💸 *Como registrar gastos e receitas:*
    Basta enviar uma mensagem normal com o valor no final — eu 
    categorizo automaticamente para você!
    • `Almoço 35,50`
    • `Uber 18`
    • `Salário 3000`

    📌 *Comandos disponíveis:*
    📊 /historico — Últimos 10 lançamentos (com ID)
    🔍 /pesquisar — Busca por categoria ou tipo
    _Ex:_ `/pesquisar Alimentação` _ou_ `/pesquisar SAIDA`
    ✏️ /corrigir — Corrige uma categoria e ensina a IA
    _Ex:_ `/corrigir 12 Lazer`
    🏷️ /categorias — Lista todas as categorias aceitas
    ❓ /ajuda — Mostra este guia novamente

    💡 _Dica: comece testando agora mesmo — mande um gasto!_
    """


def registrar_geral_handlers(bot):
    @bot.message_handler(commands=['ola'])
    def saudacao(message):
        nome = message.from_user.first_name
        bot.reply_to(message, f"Olá, {nome}! Seja bem-vindo!")

    @bot.message_handler(commands=['start', 'ajuda', 'help'])
    def boas_vindas(message):
        nome = message.from_user.first_name
        bot.reply_to(message, montar_mensagem_ajuda(nome), parse_mode="Markdown")

    @bot.message_handler(commands=['categorias'])
    def listar_categorias(message):
        cat = obter_categorias()

        mensagem = "🏷️ *Categorias disponíveis:*\n\n"

        for categoria in cat:
            mensagem += f"• {categoria}\n"

        bot.reply_to(message, mensagem, parse_mode="Markdown")