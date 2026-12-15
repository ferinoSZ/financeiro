from database.connection import get_connection
class CorrecoesDAO:
    def inserir(self, chat_id, gasto_id, descricao, categoria_anterior, categoria_corrigida, cursor=None):
        query = (
            """
            INSERT INTO financeiro.correcoes_categorizacao
            (
                chat_id, 
                gasto_id, 
                descricao, 
                categoria_anterior, 
                categoria_corrigida
            )
            VALUES (%s, %s, %s, %s, %s)
            """
        )
        valores = (chat_id, gasto_id, descricao, categoria_anterior, categoria_corrigida)


        if cursor is not None:
            cursor.execute(query, valores)
            return cursor.lastrowid
        else:
            conexao = None
            cursor_local = None

            try:
                conexao = get_connection()
                cursor_local = conexao.cursor()

                cursor_local.execute(query, valores)
                conexao.commit()

                id_correcao= cursor_local.lastrowid

            finally:
                if cursor_local is not None:
                    cursor_local.close()
                if conexao is not None:
                    conexao.close()

            return id_correcao