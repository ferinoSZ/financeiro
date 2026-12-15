from financia_db import pegar_conexao
from datetime import datetime
from servicos.categorizador import (
    categorizar,
    obter_categorias,
    registrar_correcao,
)


def registrar_gasto(data):
    chat_id = data.get('chat_id')
    descricao = data.get('descricao')
    valor = data.get('valor')
    
    if not descricao or not valor:
        return {"error": "Descrição e valor são obrigatórios."}, 400

    if not chat_id:
        return {"error": "Desculpe, usuário não identificado."}, 400

    categoria = data.get('categoria') or categorizar(descricao)

    tipo = "ENTRADA" if categoria == "Receitas" else "SAIDA"

    dia = data.get('dia')
    if not dia:
        dia = datetime.now().strftime('%Y-%m-%d')

    conexao = None
    cursor = None

    try:
        conexao = pegar_conexao()
        cursor = conexao.cursor()

        cursor.execute(
            """
            INSERT INTO financeiro.gastos
                (chat_id, descricao, categoria, valor, dia, tipo)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                chat_id,
                descricao,
                categoria,
                valor,
                dia,
                tipo
            )
        )

        conexao.commit()

    except Exception as erro:
        return {"error": f"Erro no banco de dados: {str(erro)}"}, 500

    finally:
        if cursor is not None:
            cursor.close()
        if conexao is not None:
            conexao.close()

    return {"message": "Gasto registrado com sucesso!"}

def obter_historico(chat_id,categoria=None):
    conexao = None
    cursor = None

    query = """
        SELECT id, descricao, valor, categoria, tipo, dia 
        FROM financeiro.gastos
        WHERE chat_id = %s
    """
    valores_query = [chat_id]

    if categoria:
        query += " AND categoria = %s"
        valores_query.append(categoria)

    query += " ORDER BY id DESC LIMIT 10"
    try:
        conexao = pegar_conexao()
        cursor = conexao.cursor()
        if valores_query:
            cursor.execute(query, valores_query)
        else:
            cursor.execute(query)
        resultados = cursor.fetchall()

        return resultados
    except Exception as erro:
        print(f"Erro ao buscar histórico: {erro}")
        return[]
    finally:
        if cursor is not None:
            cursor.close()
        if conexao is not None:
            conexao.close()

def buscar_gastos(chat_id, filtros):
    query = "SELECT * FROM financeiro.gastos WHERE chat_id = %s"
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

    query += " ORDER BY dia DESC"
    conexao = None
    cursor = None

    try:
        conexao = pegar_conexao()
        cursor = conexao.cursor()
        
        if valores:
            cursor.execute(query, valores)
        else:
            cursor.execute(query)
        resultados = cursor.fetchall()
        return resultados
        
    except Exception as e:
        print(f"Erro na busca dinâmica: {e}")
        return[]
    finally:
        if cursor is not None:
            cursor.close()
        if conexao is not None:
            conexao.close()

def gerar_resumo_mensal(data):
    mes = data.get('mes')
    ano = data.get('ano')

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT SUM(valor) FROM gastos WHERE YEAR(dia) = %s AND MONTH(dia) = %s", (ano, mes))
    resultado_total = cursor.fetchone()
    cursor.close()

    total = resultado_total[0] if resultado_total[0] else 0
    return {f"total do mês {mes}/{ano}": total}

def gerar_resumo_categoria(data):
    categoria = data.get('categoria')

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT SUM(valor) FROM gastos WHERE categoria = %s", (categoria,))
    resultado_categoria = cursor.fetchone()
    cursor.close()

    total = resultado_categoria[0] if resultado_categoria[0] else 0
    return {"total": total}

def editar_gasto(id, data):
    descricao = data.get('descricao')
    categoria = data.get('categoria')
    valor = data.get('valor')

    cursor = mysql.connection.cursor()
    cursor.execute("UPDATE gastos SET descricao = %s, categoria = %s, valor = %s WHERE id = %s", (descricao, categoria, valor, id))
    mysql.connection.commit()
    cursor.close()

    return {"message": "Gasto atualizado com sucesso!"}



def corrigir_categoria( chat_id, id_gasto, nova_categoria):
    if nova_categoria not in obter_categorias():
        return {
            "error": (
                f"Categoria '{nova_categoria}' inválida. "
                "Confira as categorias disponíveis."
            )
        }, 400

    conexao = None
    cursor = None

    try:
        conexao = pegar_conexao()
        cursor = conexao.cursor()

        cursor.execute(
            """
            SELECT descricao, categoria
            FROM financeiro.gastos
            WHERE id = %s 
            AND chat_id = %s
            """,
            (id_gasto, chat_id)
        )

        gasto = cursor.fetchone()

        if not gasto:
            return {"error": "Lançamento não encontrado."}, 404

        descricao = gasto["descricao"]
        categoria_anterior = gasto["categoria"]

        if categoria_anterior == nova_categoria:
            return {
                "message": "O lançamento já possui essa categoria."
            }

        cursor.execute(
            """
            UPDATE financeiro.gastos
            SET categoria = %s
            WHERE id = %s
            AND chat_id = %s
            """,
            (nova_categoria, id_gasto, chat_id)
        )

        cursor.execute(
            """
            INSERT INTO financeiro.correcoes_categorizacao
            (
                gasto_id,
                descricao,
                chat_id,
                categoria_anterior,
                categoria_corrigida
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                id_gasto,
                descricao,
                chat_id,
                categoria_anterior,
                nova_categoria
            )
        )

        id_correcao = cursor.lastrowid

        conexao.commit()

        registrar_correcao(
            id_correcao,
            descricao,
            nova_categoria
        )

        return {
            "message": (
                f"Categoria corrigida de '{categoria_anterior}' "
                f"para '{nova_categoria}' e feedback registrado!"
            )
        }

    except Exception as erro:
        if conexao is not None:
            conexao.rollback()

        return {
            "error": f"Erro ao corrigir categoria: {erro}"
        }, 500

    finally:
        if cursor is not None:
            cursor.close()
        if conexao is not None:
            conexao.close()
