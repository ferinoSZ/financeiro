from financia_db import pegar_conexao
from datetime import datetime
from servicos.categorizador import (
    categorizar,
    obter_categorias,
    registrar_correcao,
    obter_id_categoria,
    buscar_subcategoria
)


def obter_id_categoria(nome_categoria):
    conexao = None
    cursor = None

    try:
        conexao = pegar_conexao()
        cursor = conexao.cursor()

        cursor.execute(
            """
            SELECT id
            FROM financeiro.categorias
            WHERE nome = %s
              AND categoria_pai_id IS NULL
              AND status = 'ATIVA'
            """,
            (nome_categoria,)
        )

        resultado = cursor.fetchone()

        if resultado:
            return resultado["id"]

        return None

    finally:
        if cursor is not None:
            cursor.close()
        if conexao is not None:
            conexao.close()


def buscar_subcategoria(descricao, categoria_pai_id):
    conexao = None
    cursor = None

    try:
        conexao = pegar_conexao()
        cursor = conexao.cursor()

        cursor.execute(
            """
            SELECT id, nome, contexto
            FROM financeiro.categorias
            WHERE categoria_pai_id = %s
              AND status = 'ATIVA'
            """,
            (categoria_pai_id,)
        )

        subcategorias = cursor.fetchall()

        descricao_normalizada = descricao.lower()

        for subcategoria in subcategorias:
            contexto = (subcategoria["contexto"] or "").lower()
            nome = subcategoria["nome"].lower()

            if nome in descricao_normalizada:
                return subcategoria

            if contexto and any(
                termo.strip() in descricao_normalizada
                for termo in contexto.split(",")
                if termo.strip()
            ):
                return subcategoria

        return None

    finally:
        if cursor is not None:
            cursor.close()
        if conexao is not None:
            conexao.close()



def registrar_gasto(data):
    descricao = data.get('descricao')
    valor = data.get('valor')

    if not descricao or not valor:
        return {"error": "Descrição e valor são obrigatórios."}, 400

    categoria = data.get('categoria') or categorizar(descricao)

    tipo = "ENTRADA" if categoria == "Receitas" else "SAIDA"

    dia = data.get('dia')
    if not dia:
        dia = datetime.now().strftime('%Y-%m-%d')

    # Identifica uma possível subcategoria
    subcategoria_id = None

    categoria_pai_id = obter_id_categoria(categoria)

    if categoria_pai_id is not None:
        subcategoria = buscar_subcategoria(
            descricao,
            categoria_pai_id
        )

        if subcategoria is not None:
            subcategoria_id = subcategoria["id"]

    conexao = None
    cursor = None

    try:
        conexao = pegar_conexao()
        cursor = conexao.cursor()

        cursor.execute(
            """
            INSERT INTO financeiro.gastos
                (descricao, categoria, subcategoria_id, valor, dia, tipo)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                descricao,
                categoria,
                subcategoria_id,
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

def obter_historico(categoria=None):
    query = """
        SELECT id, descricao, valor, categoria, tipo, dia 
        FROM financeiro.gastos
    """
    valores_query = []

    if categoria:
        query += " WHERE categoria = %s"
        valores_query.append(categoria)

    else:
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

def buscar_gastos(filtros):
    query = "SELECT * FROM financeiro.gastos WHERE 1=1"
    valores = []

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



def corrigir_categoria(id_gasto, nova_categoria):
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
            """,
            (id_gasto,)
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
            """,
            (nova_categoria, id_gasto)
        )

        cursor.execute(
            """
            INSERT INTO financeiro.correcoes_categorizacao
            (
                gasto_id,
                descricao,
                categoria_anterior,
                categoria_corrigida
            )
            VALUES (%s, %s, %s, %s)
            """,
            (
                id_gasto,
                descricao,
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
