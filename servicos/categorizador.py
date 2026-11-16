import chromadb
from financia_db import pegar_conexao
from chromadb.utils import embedding_functions
chroma_client = chromadb.PersistentClient(path="./chroma_data")

modelo_ia = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
    )

collection = chroma_client.get_or_create_collection(
    name="colecao_db",
    embedding_function=modelo_ia
    )

colecao_correcoes = chroma_client.get_or_create_collection(
    name="colecao_correcoes",
    embedding_function=modelo_ia
)


colecao_subcategorias = chroma_client.get_or_create_collection(
    name="colecao_subcategorias",
    embedding_function=modelo_ia
)



def registrar_correcao(id_correcao, descricao, categoria):
    colecao_correcoes.upsert(
        ids=[str(id_correcao)],
        documents=[descricao],
        metadatas=[{"categoria": categoria}]
    )


dados_semente = {
    "Alimentação": "mercado, supermercado, restaurante, lanchonete, padaria, iFood, uber eats, rappy, almoço, janta, comprei pão, café da manhã, lanche, pizzaria, churrascaria, mcdonalds, burger king, feira, açougue, hortifruti",
    
    "Transporte": "combustível, posto de gasolina, abastecer, uber, 99app, ônibus, passagem, pedágio, estacionamento, metrô, trem, balsa, táxi, recarga de cartão de transporte, compra de carro, compra de moto, aquisição de veículo, carro novo, carro usado, financiamento de veículo, manutenção de carro, oficina mecânica, troca de pneus, revisão de veículo",

    "Moradia": "aluguel, imobiliária, condomínio, IPTU, manutenção da casa, reforma, material de construção, encanador, eletricista, pintor, móveis, chaveiro, conserto, faxina, diarista",
    
    "Contas": "conta de água, sabesp, conta de luz, energia elétrica, conta de internet, wifi, telefone, plano de celular, gás de cozinha, gás encanado, boleto da luz, boleto da água",
    
    "Saúde": "farmácia, remédio, dorflex, dipirona, consulta médica, exames, laboratório, academia, mensalidade da academia, dentista, plano de saúde, psicólogo, terapia, hospital, clínica",
    
    "Educação": "faculdade, mensalidade escolar, universidade, cursos, udemy, alura, livros, material escolar, papelaria, mochila, caderno, xerox, curso de inglês, pós-graduação",
    
    "Lazer": "cinema, ingresso, jogos, videogame, playstation, steam, streaming, passeios, viagens curtas, museu, show, teatro, praia, barzinho, balada, cerveja com amigos, boliche",
    
    "Vestuário": "roupas, calçados, tênis, sapatos, acessórios, blusa, calça, casaco, camisa, loja de roupas, comprar casaco, relógio, óculos de sol, boné",
    
    "Compras": "eletrônicos, celular, computador, móveis, decoração, utensílios de cozinha, eletrodomésticos, geladeira, fogão, comprar tv, amazon compras, mercado livre, shopee",
    
    "Pets": "ração, pet shop, veterinário, consulta pet, banho e tosa, vacina cachorro, remédio gato, coleira, brinquedo pet, clínica veterinária",
    
    "Trabalho": "ferramentas, software, equipamentos, cursos profissionais, linkedin premium, hospedagem de site, domínio, notebook de trabalho, mouse, teclado, material de escritório",
    
    "Impostos e Taxas": "IPVA, imposto de renda, IR, multas de trânsito, tarifas bancárias, taxa de conta, anuidade, renovação de CNH, licenciamento, taxas do governo",
    
    "Dívidas": "empréstimos, financiamento de carro, financiamento de casa, pagamento de fatura, parcela do cartão de crédito, quitação de dívida, juros",
    
    "Presentes e Doações": "presentes, presente de aniversário, caridade, doação, contribuições, vaquinha, dízimo, oferta, flores, bombom de presente",
    
    "Viagens": "hotel, airbnb, hospedagem, passagens aéreas, decolar, passeios na viagem, aluguel de carro, mala de viagem, seguro viagem, viagem de férias",
    
    "Assinaturas": "netflix, spotify, ChatGPT, chatgpt plus, amazon prime, icloud, google one, disney plus, hbo max, youtube premium, crunchyroll",
    
    "Cuidados Pessoais": "barbeiro, barbearia, corte de cabelo, salão de beleza, cosméticos, maquiagem, perfume, desodorante, sabonete, shampoo, higiene pessoal, depilação",
    
    "Outros": "diversos, outros gastos, despesas gerais, tarifa desconhecida, pix enviado sem identificação",

    
    "Eletrônicos e Acessórios": """
        Comprei um mouse Bluetooth
        Comprei um teclado mecânico
        Comprei um headset gamer
        Comprei um controle para PC
        Comprei um celular
        Comprei um monitor
        Comprei uma caixinha de som
        Comprei um acessório para meu setup
        Comprei um teclado para computador
        Comprei um mouse sem fio
    """

}

def sincronizar_dados_semente():
    for categoria, exemplos in dados_semente.items():
        collection.upsert(
            ids=[categoria],
            documents=[exemplos],
            metadatas=[{"categoria": categoria}]
        )

    print("Dados das categorias sincronizados com o ChromaDB.")


sincronizar_dados_semente()


def obter_categorias():
    conexao = None
    cursor = None

    try:
        conexao = pegar_conexao()
        cursor = conexao.cursor()

        cursor.execute("""
            SELECT nome
            FROM financeiro.categorias
            WHERE status = 'ATIVA'
              AND categoria_pai_id IS NULL
            ORDER BY nome
        """)

        categorias = cursor.fetchall()

        return [categoria["nome"] for categoria in categorias]

    except Exception as erro:
        print(f"Erro ao consultar categorias: {erro}")

        return list(dados_semente.keys())

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None:
            conexao.close()


def obter_hierarquia_categorias():
    conexao = None
    cursor = None

    try:
        conexao = pegar_conexao()
        cursor = conexao.cursor()

        cursor.execute("""
            SELECT
                filha.id,
                filha.nome,
                filha.categoria_pai_id,
                pai.nome AS categoria_pai
            FROM financeiro.categorias AS filha
            LEFT JOIN financeiro.categorias AS pai
                ON filha.categoria_pai_id = pai.id
            WHERE filha.status = 'ATIVA'
            ORDER BY pai.nome, filha.nome
        """)

        return cursor.fetchall()

    except Exception as erro:
        print(f"Erro ao consultar hierarquia: {erro}")
        return []

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None:
            conexao.close()



def obter_subcategorias(categoria_pai):
    conexao = None
    cursor = None

    try:
        conexao = pegar_conexao()
        cursor = conexao.cursor()

        cursor.execute("""
            SELECT filha.id, filha.nome
            FROM financeiro.categorias AS filha
            JOIN financeiro.categorias AS pai
                ON filha.categoria_pai_id = pai.id
            WHERE pai.nome = %s
              AND pai.status = 'ATIVA'
              AND filha.status = 'ATIVA'
            ORDER BY filha.nome
        """, (categoria_pai,))

        return cursor.fetchall()

    except Exception as erro:
        print(f"Erro ao consultar subcategorias: {erro}")
        return []

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None:
            conexao.close()



def obter_id_categoria(nome_categoria):
    conexao = None
    cursor = None

    try:
        conexao = pegar_conexao()
        cursor = conexao.cursor()

        cursor.execute("""
            SELECT id
            FROM financeiro.categorias
            WHERE nome = %s
              AND categoria_pai_id IS NULL
              AND status = 'ATIVA'
        """, (nome_categoria,))

        categoria = cursor.fetchone()

        if categoria:
            return categoria["id"]

        return None

    except Exception as erro:
        print(f"Erro ao consultar ID da categoria: {erro}")
        return None

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None:
            conexao.close()



def sincronizar_subcategorias():
    conexao = None
    cursor = None

    try:
        conexao = pegar_conexao()
        cursor = conexao.cursor()

        cursor.execute("""
            SELECT id, nome, contexto, categoria_pai_id
            FROM financeiro.categorias
            WHERE categoria_pai_id IS NOT NULL
              AND status = 'ATIVA'
        """)

        subcategorias = cursor.fetchall()

        for subcategoria in subcategorias:
            contexto = subcategoria["contexto"] or subcategoria["nome"]

            colecao_subcategorias.upsert(
                ids=[str(subcategoria["id"])],
                documents=[
                    f"{subcategoria['nome']}. Exemplos: {contexto}"
                ],
                metadatas=[{
                    "categoria_id": subcategoria["id"],
                    "categoria": subcategoria["nome"],
                    "categoria_pai_id": subcategoria["categoria_pai_id"]
                }]
            )

        print(
            f"{len(subcategorias)} subcategoria(s) sincronizada(s)."
        )

    except Exception as erro:
        print(f"Erro ao sincronizar subcategorias: {erro}")

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None:
            conexao.close()



def buscar_subcategoria(descricao, categoria_pai_id):
    try:
        if colecao_subcategorias.count() == 0:
            return None

        resultado = colecao_subcategorias.query(
            query_texts=[descricao],
            n_results=colecao_subcategorias.count(),
            where={"categoria_pai_id": categoria_pai_id},
            include=["metadatas", "distances", "documents"]
        )

        if not resultado["ids"] or not resultado["ids"][0]:
            return None

        melhor_distancia = resultado["distances"][0][0]
        melhor_metadado = resultado["metadatas"][0][0]

        # Limite experimental: precisa ser validado com testes reais.
        if melhor_distancia > 0.5:
            return None

        return {
            "id": melhor_metadado["categoria_id"],
            "nome": melhor_metadado["categoria"],
            "distancia": melhor_distancia
        }

    except Exception as erro:
        print(f"Erro ao buscar subcategoria: {erro}")
        return None


def categorizar(descricao):
    try:
        # Consulta a categoria mais próxima na base original
        resultado_base = collection.query(
            query_texts=[descricao],
            n_results=1
        )

        categoria_base = (
            resultado_base["metadatas"][0][0]["categoria"]
        )

        if colecao_correcoes.count() > 0:
            resultado_correcao = colecao_correcoes.query(
                query_texts=[descricao],
                n_results=1,
                include=["metadatas", "distances", "documents"]
            )

            categoria_correcao = (
                resultado_correcao["metadatas"][0][0]["categoria"]
            )

            distancia_correcao = (
                resultado_correcao["distances"][0][0]
            )

            if distancia_correcao < 0.5:
                return categoria_correcao

        return categoria_base

    except Exception as erro:
        print(f"Erro ao categorizar: {erro}")
        return "Outros"



def categorizar_com_aprendizado(descricao):
    try:
        resultado_base = collection.query(
            query_texts=[descricao],
            n_results=1,
            include=["metadatas", "distances"]
        )

        categoria_base = (
            resultado_base["metadatas"][0][0]["categoria"]
        )

        distancia_base = resultado_base["distances"][0][0]

        if colecao_correcoes.count() == 0:
            return {
                "status": "normal",
                "categoria": categoria_base
            }

        resultado_correcao = colecao_correcoes.query(
            query_texts=[descricao],
            n_results=3,
            include=["metadatas", "distances", "documents"]
        )

        for i in range(len(resultado_correcao["documents"][0])):
            descricao_encontrada = resultado_correcao["documents"][0][i]
            categoria_encontrada = resultado_correcao["metadatas"][0][i]["categoria"]
            distancia_encontrada = resultado_correcao["distances"][0][i]

            print(
                f"\nResultado {i + 1}"
                f"\nDescrição: {descricao_encontrada}"
                f"\nCategoria: {categoria_encontrada}"
                f"\nDistância: {distancia_encontrada:.4f}"
            )


            correcoes = []

            for i in range(len(resultado_correcao["documents"][0])):
                correcoes.append({
                    "descricao": resultado_correcao["documents"][0][i],
                    "categoria": resultado_correcao["metadatas"][0][i]["categoria"],
                    "distancia": resultado_correcao["distances"][0][i]
                })

            for correcao in correcoes:
                print(
                    f"\nCorreção: {correcao['descricao']}"
                    f"\nCategoria: {correcao['categoria']}"
                    f"\nDistância: {correcao['distancia']:.4f}"
                )

            melhor_correcao = correcoes[0]
            categoria_correcao = melhor_correcao["categoria"]
            distancia_correcao = melhor_correcao["distancia"]

            categorias_proximas = {
                correcao["categoria"]
                for correcao in correcoes
                if correcao["distancia"] <= distancia_correcao + 0.05
            }

            
            if len(categorias_proximas) > 1:
                print("Correções conflitantes. Solicitando confirmação.")
                return {
                    "status": "confirmar",
                    "categoria_base": categoria_base,
                    "categoria_sugerida": categoria_correcao
                }


            if distancia_correcao < 0.35:
                return {
                    "status": "automatico",
                    "categoria": categoria_correcao
                }

            if distancia_correcao < 0.5:
                return {
                    "status": "confirmar",
                    "categoria_base": categoria_base,
                    "categoria_sugerida": categoria_correcao
                }

            return {
                "status": "normal",
                "categoria": categoria_base
            }


    except Exception as erro:
        print(f"Erro ao categorizar com aprendizado: {erro}")

        return {
            "status": "normal",
            "categoria": "Outros"
        }



# TESTE  
    
if __name__ == "__main__":
    registros = colecao_correcoes.get(
        include=["documents", "metadatas"]
    )

    for descricao, metadados in zip(
        registros["documents"],
        registros["metadatas"]
    ):
        print(f"{descricao} -> {metadados['categoria']}")