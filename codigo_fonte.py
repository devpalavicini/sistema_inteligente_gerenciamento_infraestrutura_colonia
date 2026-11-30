# -*- coding: utf-8 -*-
"""
SIGIC - Sistema Inteligente de Gerenciamento da Infraestrutura da Colônia
Aurora Siger | Projeto acadêmico demonstrativo

Execução: python codigo_fonte.py
Dependências: somente a biblioteca padrão do Python.
Os dados são simulados para fins didáticos; não representam telemetria real.
"""

import math

# ----------------------------------------------------------------------
# 1. DADOS DA COLÔNIA
# ----------------------------------------------------------------------

# Tuplas: informações cadastrais fixas dos módulos.
# (nome, consumo_kwh_dia, prioridade, capacidade_armazenamento, comunicacao, status)
MODULOS_FIXOS = [
    ("Centro de Controle", 90, 5, 120, "Alta", "Ativo"),
    ("Armazenamento de Energia", 25, 5, 1200, "Alta", "Ativo"),
    ("Habitação", 180, 5, 300, "Alta", "Ativo"),
    ("Agricultura", 140, 4, 180, "Média", "Ativo"),
    ("Laboratório Científico", 110, 2, 100, "Média", "Ativo"),
    ("Comunicação", 45, 5, 80, "Alta", "Ativo"),
    ("Suporte Médico", 80, 5, 100, "Alta", "Ativo"),
    ("Produção de Oxigênio", 160, 5, 220, "Alta", "Ativo"),
]

# Dicionários: consulta rápida dos dados de cada módulo.
MODULOS = {}
for item in MODULOS_FIXOS:
    MODULOS[item[0]] = {
        "consumo": item[1],
        "prioridade": item[2],
        "capacidade": item[3],
        "comunicacao": item[4],
        "status": item[5]
    }

NOMES = list(MODULOS.keys())

# Lista de arestas: (origem, destino, custo).
# O custo é um índice relativo de distribuição/rota, não quilômetros.
CONEXOES = [
    ("Armazenamento de Energia", "Centro de Controle", 2),
    ("Armazenamento de Energia", "Habitação", 4),
    ("Armazenamento de Energia", "Agricultura", 3),
    ("Armazenamento de Energia", "Laboratório Científico", 5),
    ("Centro de Controle", "Comunicação", 2),
    ("Centro de Controle", "Produção de Oxigênio", 3),
    ("Centro de Controle", "Suporte Médico", 4),
    ("Habitação", "Suporte Médico", 2),
    ("Habitação", "Produção de Oxigênio", 3),
    ("Agricultura", "Produção de Oxigênio", 4),
    ("Laboratório Científico", "Comunicação", 3),
    ("Comunicação", "Suporte Médico", 5),
]

# Lista de adjacência: cada módulo guarda seus vizinhos e pesos.
GRAFO = {}
for nome in NOMES:
    GRAFO[nome] = []
for origem, destino, custo in CONEXOES:
    GRAFO[origem].append((destino, custo))
    GRAFO[destino].append((origem, custo))

# Matriz de adjacência ponderada. Zero significa ausência de conexão.
MATRIZ = []
for origem in NOMES:
    linha = []
    for destino in NOMES:
        peso = 0
        for vizinho, custo in GRAFO[origem]:
            if vizinho == destino:
                peso = custo
        linha.append(peso)
    MATRIZ.append(linha)

# Parâmetros operacionais simulados.
BATERIA_ATUAL_KWH = 900.0
GERACAO_SOLAR_KWH_DIA = 520.0
TEMPERATURA_INTERNA = 22.0
TRIPULANTES = 6.0
INDICE_AGRICOLA = 65.0


# ----------------------------------------------------------------------
# 2. ALGORITMOS DE GRAFOS
# ----------------------------------------------------------------------

def bfs(origem):
    """Busca em largura: percorre a rede por camadas."""
    if origem not in GRAFO:
        return []
    fila = [origem]
    visitados = [origem]
    ordem = []
    while fila:
        atual = fila.pop(0)
        ordem.append(atual)
        for vizinho, custo in GRAFO[atual]:
            if vizinho not in visitados:
                visitados.append(vizinho)
                fila.append(vizinho)
    return ordem


def dfs(origem):
    """Busca em profundidade iterativa, usando uma pilha."""
    if origem not in GRAFO:
        return []
    pilha = [origem]
    visitados = []
    while pilha:
        atual = pilha.pop()
        if atual not in visitados:
            visitados.append(atual)
            # A inversão mantém uma ordem de visita previsível.
            vizinhos = GRAFO[atual]
            for vizinho, custo in reversed(vizinhos):
                if vizinho not in visitados:
                    pilha.append(vizinho)
    return visitados


def dijkstra(origem, destino):
    """Menor caminho em grafo ponderado com pesos não negativos."""
    if origem not in GRAFO or destino not in GRAFO:
        return None, float("inf")

    distancias = {}
    anteriores = {}
    nao_visitados = []

    for nome in NOMES:
        distancias[nome] = float("inf")
        anteriores[nome] = None
        nao_visitados.append(nome)
    distancias[origem] = 0

    while nao_visitados:
        atual = min(nao_visitados, key=lambda nome: distancias[nome])
        nao_visitados.remove(atual)

        if distancias[atual] == float("inf"):
            break
        if atual == destino:
            break

        for vizinho, peso in GRAFO[atual]:
            nova_distancia = distancias[atual] + peso
            if nova_distancia < distancias[vizinho]:
                distancias[vizinho] = nova_distancia
                anteriores[vizinho] = atual

    if distancias[destino] == float("inf"):
        return None, float("inf")

    caminho = []
    atual = destino
    while atual is not None:
        caminho.insert(0, atual)
        atual = anteriores[atual]
    return caminho, distancias[destino]


def componentes_conexas():
    """Conta componentes usando DFS."""
    visitados = []
    componentes = []
    for nome in NOMES:
        if nome not in visitados:
            componente = dfs_restrita(nome, visitados)
            componentes.append(componente)
            for item in componente:
                if item not in visitados:
                    visitados.append(item)
    return componentes


def dfs_restrita(origem, ja_visitados):
    pilha = [origem]
    componente = []
    while pilha:
        atual = pilha.pop()
        if atual not in ja_visitados and atual not in componente:
            componente.append(atual)
            for vizinho, peso in GRAFO[atual]:
                if vizinho not in ja_visitados and vizinho not in componente:
                    pilha.append(vizinho)
    return componente


def conexos_com_aresta_removida(aresta_removida):
    """Verifica se todos os módulos continuam alcançáveis sem uma aresta."""
    origem, destino = aresta_removida
    fila = [NOMES[0]]
    visitados = [NOMES[0]]
    while fila:
        atual = fila.pop(0)
        for vizinho, peso in GRAFO[atual]:
            mesma_aresta = (
                (atual == origem and vizinho == destino) or
                (atual == destino and vizinho == origem)
            )
            if not mesma_aresta and vizinho not in visitados:
                visitados.append(vizinho)
                fila.append(vizinho)
    return len(visitados) == len(NOMES)


def conexoes_criticas():
    """Uma aresta é crítica se sua remoção desconectar a rede."""
    criticas = []
    for origem, destino, peso in CONEXOES:
        if not conexos_com_aresta_removida((origem, destino)):
            criticas.append((origem, destino, peso))
    return criticas


# ----------------------------------------------------------------------
# 3. REGRESSÃO LINEAR MÚLTIPLA - MÍNIMOS QUADRADOS
# ----------------------------------------------------------------------

# Dados sintéticos: temperatura interna, tripulantes, índice agrícola,
# consumo diário total observado em kWh.
DADOS_HISTORICOS = [
    (18, 4, 35, 690),
    (19, 5, 40, 725),
    (20, 5, 50, 748),
    (21, 6, 45, 770),
    (22, 6, 55, 795),
    (23, 7, 60, 835),
    (24, 7, 65, 850),
    (25, 8, 70, 890),
    (20, 4, 75, 790),
    (22, 5, 80, 830),
    (24, 6, 85, 870),
    (26, 8, 90, 930),
]


def resolver_sistema(matriz, vetor):
    """Resolve sistema linear por eliminação de Gauss."""
    n = len(vetor)
    a = []
    for i in range(n):
        a.append(matriz[i][:] + [vetor[i]])

    for coluna in range(n):
        pivo = coluna
        for linha in range(coluna + 1, n):
            if abs(a[linha][coluna]) > abs(a[pivo][coluna]):
                pivo = linha
        if abs(a[pivo][coluna]) < 1e-12:
            raise ValueError("Matriz singular: não foi possível ajustar o modelo.")

        a[coluna], a[pivo] = a[pivo], a[coluna]
        divisor = a[coluna][coluna]
        for j in range(coluna, n + 1):
            a[coluna][j] = a[coluna][j] / divisor

        for linha in range(n):
            if linha != coluna:
                fator = a[linha][coluna]
                for j in range(coluna, n + 1):
                    a[linha][j] -= fator * a[coluna][j]

    return [a[i][n] for i in range(n)]


def ajustar_regressao_linear():
    """Ajusta Y = beta0 + beta1*T + beta2*tripulantes + beta3*agricultura."""
    X = []
    Y = []
    for temperatura, tripulantes, agricultura, consumo in DADOS_HISTORICOS:
        X.append([1.0, temperatura, tripulantes, agricultura])
        Y.append(float(consumo))

    colunas = len(X[0])
    xtx = []
    xty = []
    for i in range(colunas):
        linha = []
        for j in range(colunas):
            soma = 0
            for k in range(len(X)):
                soma += X[k][i] * X[k][j]
            linha.append(soma)
        xtx.append(linha)

        soma_y = 0
        for k in range(len(X)):
            soma_y += X[k][i] * Y[k]
        xty.append(soma_y)

    betas = resolver_sistema(xtx, xty)
    previsoes = []
    for linha in X:
        previsao = 0
        for i in range(len(betas)):
            previsao += betas[i] * linha[i]
        previsoes.append(previsao)

    erros = []
    media_y = sum(Y) / len(Y)
    soma_total = 0
    soma_residuos = 0
    for i in range(len(Y)):
        erro = Y[i] - previsoes[i]
        erros.append(erro)
        soma_residuos += erro ** 2
        soma_total += (Y[i] - media_y) ** 2

    mse = soma_residuos / len(Y)
    mae = sum(abs(e) for e in erros) / len(erros)
    r2 = 1 - (soma_residuos / soma_total) if soma_total else 0
    return betas, mse, mae, r2


def prever_consumo(temperatura, tripulantes, agricultura):
    betas, mse, mae, r2 = ajustar_regressao_linear()
    previsao = (
        betas[0] + betas[1] * temperatura +
        betas[2] * tripulantes + betas[3] * agricultura
    )
    return previsao, betas, mse, mae, r2


# ----------------------------------------------------------------------
# 4. CÁLCULO DIFERENCIAL E OTIMIZAÇÃO
# ----------------------------------------------------------------------

def custo_operacional(percentual_ajuste):
    """
    Função ilustrativa de custo energético equivalente:
    C(x) = 0.02*x² - 2*x + 120.
    x representa o percentual de ajuste de cargas flexíveis (0 a 100).
    """
    x = percentual_ajuste
    return 0.02 * x * x - 2 * x + 120


def derivada_custo(percentual_ajuste):
    """Derivada C'(x) = 0.04*x - 2, taxa instantânea de variação."""
    return 0.04 * percentual_ajuste - 2


def encontrar_ajuste_otimo():
    """Busca o menor custo no intervalo permitido, em passos de 1%."""
    melhor_x = 0
    menor_custo = custo_operacional(0)
    for x in range(0, 101):
        custo = custo_operacional(x)
        if custo < menor_custo:
            menor_custo = custo
            melhor_x = x
    return melhor_x, menor_custo, derivada_custo(melhor_x)


# ----------------------------------------------------------------------
# 5. REGRESSÃO LOGÍSTICA - CLASSIFICAÇÃO BINÁRIA
# ----------------------------------------------------------------------

# Cada amostra: (percentual_bateria, razao_consumo_geracao, falhas_criticas, risco)
# Base didática simulada. Risco=1 representa cenário que exige atenção.
DADOS_RISCO = [
    (95, 0.70, 0, 0), (90, 0.85, 0, 0), (85, 0.95, 0, 0),
    (80, 1.00, 0, 0), (75, 0.90, 0, 0), (70, 1.05, 0, 0),
    (65, 1.10, 0, 0), (60, 0.95, 0, 0), (55, 1.05, 0, 0),
    (50, 1.10, 0, 0), (45, 1.00, 0, 0), (40, 1.12, 0, 0),
    (35, 1.18, 0, 1), (30, 1.20, 0, 1), (25, 1.05, 0, 1),
    (20, 1.00, 1, 1), (15, 1.25, 1, 1), (10, 1.35, 2, 1),
    (50, 1.30, 1, 1), (80, 1.25, 1, 1), (90, 1.40, 0, 1),
    (28, 0.90, 1, 1), (42, 1.28, 0, 1), (68, 1.22, 0, 1),
]


def sigmoide(z):
    if z < -60:
        return 0.0
    if z > 60:
        return 1.0
    return 1.0 / (1.0 + math.exp(-z))


def treinar_logistica():
    """
    Treinamento por gradiente descendente, minimizando entropia cruzada.
    Variáveis normalizadas para melhorar a estabilidade numérica.
    """
    X = []
    Y = []
    for bateria, razao, falhas, risco in DADOS_RISCO:
        X.append([1.0, bateria / 100.0, razao, float(falhas)])
        Y.append(float(risco))

    betas = [0.0, 0.0, 0.0, 0.0]
    taxa = 0.15
    iteracoes = 3500
    n = len(X)

    for passo in range(iteracoes):
        gradientes = [0.0, 0.0, 0.0, 0.0]
        for i in range(n):
            z = sum(betas[j] * X[i][j] for j in range(4))
            p = sigmoide(z)
            erro = p - Y[i]
            for j in range(4):
                gradientes[j] += erro * X[i][j]

        for j in range(4):
            gradientes[j] = gradientes[j] / n
            if j > 0:
                gradientes[j] += 0.001 * betas[j]
            betas[j] -= taxa * gradientes[j]

    return betas


def classificar_risco(bateria, razao, falhas):
    betas = treinar_logistica()
    x = [1.0, bateria / 100.0, razao, float(falhas)]
    z = sum(betas[i] * x[i] for i in range(4))
    probabilidade = sigmoide(z)
    classe = 1 if probabilidade >= 0.5 else 0
    return probabilidade, classe, betas


def metricas_logistica():
    betas = treinar_logistica()
    vp = vn = fp = fn = 0
    for bateria, razao, falhas, real in DADOS_RISCO:
        x = [1.0, bateria / 100.0, razao, float(falhas)]
        p = sigmoide(sum(betas[i] * x[i] for i in range(4)))
        previsto = 1 if p >= 0.5 else 0
        if previsto == 1 and real == 1:
            vp += 1
        elif previsto == 0 and real == 0:
            vn += 1
        elif previsto == 1 and real == 0:
            fp += 1
        else:
            fn += 1

    total = vp + vn + fp + fn
    acuracia = (vp + vn) / total if total else 0
    precisao = vp / (vp + fp) if (vp + fp) else 0
    recall = vp / (vp + fn) if (vp + fn) else 0
    f1 = (2 * precisao * recall / (precisao + recall)
          if (precisao + recall) else 0)
    return vp, vn, fp, fn, acuracia, precisao, recall, f1


# ----------------------------------------------------------------------
# 6. SIMULAÇÃO INTEGRADA E REGRAS DE OPERAÇÃO
# ----------------------------------------------------------------------

def simular_operacao():
    consumo_previsto, betas, mse, mae, r2 = prever_consumo(
        TEMPERATURA_INTERNA, TRIPULANTES, INDICE_AGRICOLA
    )
    saldo = GERACAO_SOLAR_KWH_DIA - consumo_previsto
    autonomia = (
        BATERIA_ATUAL_KWH / abs(saldo)
        if saldo < 0 else float("inf")
    )

    prob, classe, _ = classificar_risco(
        (BATERIA_ATUAL_KWH / 1200.0) * 100.0,
        consumo_previsto / GERACAO_SOLAR_KWH_DIA,
        0
    )

    print("\n========== SIMULAÇÃO OPERACIONAL ==========")
    print("Consumo previsto: {:.2f} kWh/dia".format(consumo_previsto))
    print("Geração solar: {:.2f} kWh/dia".format(GERACAO_SOLAR_KWH_DIA))
    print("Saldo diário (geração - consumo): {:.2f} kWh".format(saldo))
    if saldo < 0:
        print("Autonomia estimada da bateria: {:.2f} dias".format(autonomia))
    else:
        print("A geração diária cobre o consumo previsto.")
    print("Probabilidade estimada de risco: {:.1f}%".format(prob * 100))

    if classe == 1:
        print("CLASSIFICAÇÃO: ALERTA ENERGÉTICO.")
        print("Ação sugerida: preservar oxigênio, suporte médico, habitação e controle.")
        print("Adiar cargas flexíveis do laboratório e ajustar ciclos agrícolas.")
    else:
        print("CLASSIFICAÇÃO: OPERAÇÃO NORMAL.")
        print("Manter monitoramento e registrar novas medições.")

    print("\nPrioridades de sobrevivência:")
    for nome in sorted(MODULOS, key=lambda n: MODULOS[n]["prioridade"], reverse=True):
        print("- {} (prioridade {})".format(nome, MODULOS[nome]["prioridade"]))


# ----------------------------------------------------------------------
# 7. MENU DO TERMINAL
# ----------------------------------------------------------------------

def mostrar_rede():
    print("\nREDE DA AURORA SIGER")
    for nome in NOMES:
        vizinhos = []
        for destino, peso in GRAFO[nome]:
            vizinhos.append("{} [{}]".format(destino, peso))
        print("\n{} -> {}".format(nome, ", ".join(vizinhos)))


def consultar_modulo():
    print("\nMÓDULOS DISPONÍVEIS")
    for i, nome in enumerate(NOMES, 1):
        print("{}. {}".format(i, nome))
    try:
        escolha = int(input("Escolha o número do módulo: "))
        if escolha < 1 or escolha > len(NOMES):
            print("Opção inválida.")
            return
        nome = NOMES[escolha - 1]
        dados = MODULOS[nome]
        print("\n{}".format(nome.upper()))
        print("Consumo: {} kWh/dia".format(dados["consumo"]))
        print("Prioridade: {}/5".format(dados["prioridade"]))
        print("Capacidade de armazenamento: {}".format(dados["capacidade"]))
        print("Necessidade de comunicação: {}".format(dados["comunicacao"]))
        print("Status: {}".format(dados["status"]))
    except ValueError:
        print("Digite um número válido.")


def executar_rotas():
    origem = "Armazenamento de Energia"
    print("\nDESTINOS:")
    for i, nome in enumerate(NOMES, 1):
        print("{}. {}".format(i, nome))
    try:
        escolha = int(input("Escolha o destino: "))
        if escolha < 1 or escolha > len(NOMES):
            print("Opção inválida.")
            return
        destino = NOMES[escolha - 1]
        caminho, custo = dijkstra(origem, destino)
        if caminho:
            print("\nMenor rota de distribuição:")
            print(" -> ".join(caminho))
            print("Custo total da rota: {}".format(custo))
        else:
            print("Não existe caminho disponível.")
    except ValueError:
        print("Digite um número válido.")


def mostrar_modelos():
    consumo, betas, mse, mae, r2 = prever_consumo(
        TEMPERATURA_INTERNA, TRIPULANTES, INDICE_AGRICOLA
    )
    print("\nREGRESSÃO LINEAR MÚLTIPLA")
    print("Y = beta0 + beta1*T + beta2*tripulantes + beta3*índice agrícola")
    print("Coeficientes:", [round(b, 4) for b in betas])
    print("Previsão atual: {:.2f} kWh/dia".format(consumo))
    print("MSE: {:.4f} | MAE: {:.4f} | R²: {:.4f}".format(mse, mae, r2))

    x_otimo, custo_min, derivada = encontrar_ajuste_otimo()
    print("\nCÁLCULO DIFERENCIAL")
    print("C(x) = 0.02x² - 2x + 120")
    print("C'(x) = 0.04x - 2")
    print("Ajuste de cargas flexíveis sugerido: {}%".format(x_otimo))
    print("Custo mínimo estimado: {:.2f}".format(custo_min))
    print("Derivada no ponto encontrado: {:.2f}".format(derivada))

    vp, vn, fp, fn, ac, pr, re, f1 = metricas_logistica()
    print("\nREGRESSÃO LOGÍSTICA")
    print("Matriz de confusão: VP={}, VN={}, FP={}, FN={}".format(vp, vn, fp, fn))
    print("Acurácia: {:.3f} | Precisão: {:.3f} | Recall: {:.3f} | F1: {:.3f}".format(
        ac, pr, re, f1
    ))


def mostrar_conexoes_criticas():
    criticas = conexoes_criticas()
    print("\nANÁLISE DE CONEXÕES CRÍTICAS")
    if not criticas:
        print("Nenhuma aresta isolada desconecta a rede neste cenário.")
    else:
        for origem, destino, peso in criticas:
            print("ATENÇÃO: {} <-> {} (custo {})".format(origem, destino, peso))


def menu():
    while True:
        print("\n" + "=" * 58)
        print(" SIGIC - AURORA SIGER")
        print("=" * 58)
        print("1 - Visualizar rede e lista de adjacência")
        print("2 - Consultar módulo")
        print("3 - Executar BFS (busca em largura)")
        print("4 - Executar DFS (busca em profundidade)")
        print("5 - Encontrar menor rota com Dijkstra")
        print("6 - Analisar conexões críticas")
        print("7 - Visualizar matriz de adjacência")
        print("8 - Executar modelos matemáticos")
        print("9 - Simular operação energética")
        print("0 - Encerrar")
        opcao = input("Selecione uma opção: ").strip()

        if opcao == "1":
            mostrar_rede()
        elif opcao == "2":
            consultar_modulo()
        elif opcao == "3":
            print("\nBFS:", " -> ".join(bfs("Armazenamento de Energia")))
        elif opcao == "4":
            print("\nDFS:", " -> ".join(dfs("Armazenamento de Energia")))
        elif opcao == "5":
            executar_rotas()
        elif opcao == "6":
            mostrar_conexoes_criticas()
        elif opcao == "7":
            print("\nORDEM:", NOMES)
            for linha in MATRIZ:
                print(linha)
        elif opcao == "8":
            mostrar_modelos()
        elif opcao == "9":
            simular_operacao()
        elif opcao == "0":
            print("SIGIC encerrado. Dados simulados preservados nesta execução.")
            break
        else:
            print("Opção não reconhecida. Tente novamente.")


if __name__ == "__main__":
    menu()
