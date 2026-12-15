from database.connection import get_connection

class GastosDAO:
    def inserir(self, chat_id, descricao, categoria, valor, dia, tipo):
        conexao = None
        cursor = None
        try:
            query = """
                INSERT INTO financeiro.gastos (chat_id, descricao, categoria, valor, dia, tipo)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            conexao = get_connection()
            cursor = conexao.cursor()
            cursor.execute(query, (chat_id, descricao, categoria, valor, dia, tipo))
            conexao.commit()
            novo_id = cursor.lastrowid

            return novo_id
        
        except Exception as erro:
            raise Exception(f"Erro ao inserir gasto: {str(erro)}")
        
        finally:
            if cursor is not None:
                cursor.close()
            if conexao is not None:
                conexao.close()

    def buscar(self, chat_id, filtros=None, limite=None):
        filtros = filtros or {}
        query = "SELECT id, descricao, valor, categoria, tipo, dia FROM financeiro.gastos WHERE chat_id = %s"
        valores = [chat_id]

        if 'categoria' in filtros:
            query += " AND categoria = %s"
            valores.append(filtros['categoria'])

        if 'data' in filtros:
            query += " AND dia = %s"
            valores.append(filtros['data'])

        if 'mes' in filtros:
            query += " AND MONTH(dia) = %s"
            valores.append(filtros['mes'])
            
        if 'tipo' in filtros:
            query += " AND tipo = %s"
            valores.append(filtros['tipo'])

        query += " ORDER BY dia DESC, id DESC"

        if limite is not None:
            query += " LIMIT %s"
            valores.append(limite)
        conexao = None
        cursor = None
        try:
            conexao = get_connection()
            cursor = conexao.cursor()

            cursor.execute(query, valores)

            linha = cursor.fetchall()
        finally:
            if cursor is not None:
                cursor.close()
            if conexao is not None:
                conexao.close()

        return linha

    def buscar_por_id(self, chat_id, id_gasto):
        query = """
            SELECT id, descricao, categoria, valor, dia, tipo 
            FROM financeiro.gastos 
            WHERE id = %s  
            AND chat_id = %s
        """
        valores = (id_gasto, chat_id)

        conexao = None
        cursor = None
        try:
            conexao = get_connection()
            cursor = conexao.cursor()

            cursor.execute(query, valores)
            linhas = cursor.fetchone()
        finally:
            if cursor is not None:
                cursor.close()
            if conexao is not None:
                conexao.close()

        return linhas


    def atualizar_categoria(self, chat_id, id_gasto, nova_categoria, cursor=None):
        query = """
            UPDATE financeiro.gastos SET categoria = %s WHERE id = %s AND chat_id = %s
        """

        valores = nova_categoria, id_gasto, chat_id

        if cursor is not None:
            cursor.execute(query, valores)
            return
        else:
            conexao = None
            cursor_local = None

            try:
                conexao = get_connection()
                cursor_local = conexao.cursor()

                cursor_local.execute(query, valores)
                conexao.commit()
            finally:
                if cursor_local is not None:
                    cursor_local.close()
                if conexao is not None:
                    conexao.close()
