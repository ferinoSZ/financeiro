from handlers.geral_handler import registrar_geral_handlers
from handlers.consulta_handler import registrar_consulta_handlers
from handlers.correcao_handler import registrar_correcao_handlers
from handlers.gasto_handler import registrar_gasto_handlers

def registrar_handlers(bot, gastos_service):
    registrar_geral_handlers(bot)
    registrar_consulta_handlers(bot, gastos_service)
    registrar_correcao_handlers(bot, gastos_service)
    registrar_gasto_handlers(bot, gastos_service)