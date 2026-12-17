from datetime import datetime

from database.connection import get_connection
from database.gastos_dao import GastosDAO
from database.correcoes_dao import CorrecoesDAO

from services.categorizer_service import (
    categorizar,
    obter_categorias,
    registrar_correcao
)

class GastoService:
    def __init__(self, gastos_dao=None, correcoes_dao=None):
        self.gastos_dao = gastos_dao or GastosDAO()
        self.correcoes_dao = correcoes_dao or CorrecoesDAO()

    def registrar_gasto(self, chat_id, data):
        descricao = data.get('descricao')
        valor = data.get('valor')

        if not chat_id:
            return {"error": "Usuário não autenticado"}, 400

        if not valor or not descricao:
            return {"error": "descrição e valores são obrigatórios"}, 400

        categoria = data.get('categoria') or categorizar(descricao)

        tipo = "ENTRADA" if categoria == "Receitas" else "SAIDA"

        if not data.get('dia'):
            dia = datetime.now().strftime('%Y-%m-%d')
        else:
            dia = data.get('dia')

        try:
            self.gastos_dao.inserir(chat_id, descricao, categoria, valor, dia, tipo)
            return {"message": "Gasto registrado com sucesso"}
        
        except Exception as erro:
            return {"error": f"Erro ao registrar gasto: {str(erro)}"}, 500

    def obter_historico(self, chat_id, limite=10):
        try:
            return self.gastos_dao.buscar(chat_id, limite=limite)

        except Exception as erro:
            print(f"Erro ao buscar histórico: {erro}")
            return []

    def buscar_gastos(self, chat_id, filtros):
        try:
            return self.gastos_dao.buscar(chat_id, filtros=filtros)

        except Exception as erro:
           print(f"Erro ao buscar dado: {erro}")
           return []

    def corrigir_categoria(self, chat_id, id_gasto, nova_categoria):
        if nova_categoria not in obter_categorias():
            return {"error": "Categoria não encontrada no sistema. Por gentilezatente outra categoria!!"}, 400 

        pesquisa = self.gastos_dao.buscar_por_id(chat_id, id_gasto) 

        if not pesquisa:
            return {"error": "Registro do gasto não foi encontrado. Por favor, verifique o ID e tente novamente!!"}, 404
        
        descricao = pesquisa["descricao"]
        categoria_anterior = pesquisa["categoria"]

        if nova_categoria == categoria_anterior:
            return {"message": "A categoria inserida já está atribuída a esse registro..."}

        conexao = None
        cursor = None

        try:
            conexao = get_connection()
            cursor = conexao.cursor()

            self.gastos_dao.atualizar_categoria(chat_id, id_gasto, nova_categoria, cursor=cursor)
            id_correcao = self.correcoes_dao.inserir(chat_id, id_gasto, descricao, categoria_anterior, nova_categoria, cursor=cursor)

            conexao.commit()

        except Exception as erro:
            if conexao is not None:
                conexao.rollback()
            return {"error": f"Erro ao corrigir categoria: {erro}"}, 500
            
        finally:
            if cursor is not None:
                cursor.close()
            if conexao is not None:
                conexao.close()

        registrar_correcao(id_correcao, descricao, nova_categoria)
        return {"message": "Correçao feita com sucesso!!"}