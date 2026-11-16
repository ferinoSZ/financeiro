
from servicos.categorizador import obter_id_categoria

print("Moradia:", obter_id_categoria("Moradia"))
print("Transporte:", obter_id_categoria("Transporte"))
print("Categoria inexistente:", obter_id_categoria("Categoria inválida"))
