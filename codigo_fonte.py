# -*- coding: utf-8 -*-
"""
SIGIC - Sistema Inteligente de Gerenciamento da Infraestrutura da Colônia
Aurora Siger | Projeto acadêmico demonstrativo

Execução: python codigo_fonte.py
Dependências: somente a biblioteca padrão do Python (math e os).
Arquivo auxiliar: arquivos_auxiliares/historico_consumo_simulado.csv
Os dados são simulados para fins didáticos; não representam telemetria real.
"""

import math
import os

# ----------------------------------------------------------------------
# 1. DADOS DA COLÔNIA
# ----------------------------------------------------------------------

# Tuplas: informações cadastrais fixas dos módulos.
# (nome, consumo_kwh_dia, prioridade, capacidade_armazenamento, comunicacao, status_inicial)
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

# Situações operacionais possíveis de um módulo.
STATUS_POSSIVEIS = ("Ativo", "Em manutenção", "Em alerta")

# Fração do consumo que pode ser adiada em caso de déficit (rede inteligente).
# Módulos vitais não têm carga flexível.
CARGA_FLEXIVEL = {
    "Laboratório Científico": 0.80,
    "Agricultura": 0.20,
}

# Dicionários: consulta rápida dos dados de cada módulo (chave = nome).
# O status fica no dicionário porque pode mudar durante a execução.
MODULOS = {}
for item in MODULOS_FIXOS:
    MODULOS[item[0]] = {
        "consumo": item[1],
        "prioridade": item[2],
        "capacidade": item[3],
        "comunicacao": item[4],
        "status": item[5],
    }

NOMES = list(MODULOS.keys())
ORIGEM_ENERGIA = "Armazenamento de Energia"

# Lista de arestas: (origem, destino, distância em metros).
# O peso é o comprimento do cabo de energia/dados entre os módulos.
CONEXOES = [
    ("Armazenamento de Energia", "Centro de Controle", 20),
    ("Armazenamento de Energia", "Habitação", 40),
    ("Armazenamento de Energia", "Agricultura", 30),
    ("Armazenamento de Energia", "Laboratório Científico", 50),
    ("Centro de Controle", "Comunicação", 20),
    ("Centro de Controle", "Produção de Oxigênio", 30),
    ("Centro de Controle", "Suporte Médico", 40),
    ("Habitação", "Suporte Médico", 20),
    ("Habitação", "Produção de Oxigênio", 30),
    ("Agricultura", "Produção de Oxigênio", 40),
    ("Laboratório Científico", "Comunicação", 30),
    ("Comunicação", "Suporte Médico", 50),
]

# Lista de adjacência: cada módulo guarda seus vizinhos e as distâncias.
GRAFO = {}
for nome in NOMES:
    GRAFO[nome] = []
for origem, destino, distancia in CONEXOES:
    GRAFO[origem].append((destino, distancia))
    GRAFO[destino].append((origem, distancia))

# Matriz de adjacência ponderada (metros). Zero significa ausência de conexão.
MATRIZ = []
for origem in NOMES:
    linha = []
    for destino in NOMES:
        peso = 0
        for vizinho, distancia in GRAFO[origem]:
            if vizinho == destino:
                peso = distancia
        linha.append(peso)
    MATRIZ.append(linha)

# Parâmetros operacionais simulados do cenário padrão.
BATERIA_ATUAL_KWH = 900.0
CAPACIDADE_BATERIA_KWH = 1200.0
GERACAO_SOLAR_KWH_DIA = 900.0
TEMPERATURA_INTERNA = 22.0
TRIPULANTES = 6.0
INDICE_AGRICOLA = 65.0

# Coeficiente didático de perda na distribuição:
# perda (kWh/dia) = R_PERDA * distância (m) * energia transmitida (kWh/dia)²
R_PERDA = 0.000002


# ----------------------------------------------------------------------
# 2. ALGORITMOS DE GRAFOS
# ----------------------------------------------------------------------

def operando(nome):
    """Um módulo em manutenção fica fora da rede (não recebe nem repassa energia)."""
    return MODULOS[nome]["status"] != "Em manutenção"


def vizinhos_ativos(nome, arestas_bloqueadas=None):
    """Retorna os vizinhos que estão operando, ignorando conexões bloqueadas."""
    resultado = []
    for vizinho, distancia in GRAFO[nome]:
        if not operando(vizinho):
            continue
        if arestas_bloqueadas and (
            (nome, vizinho) in arestas_bloqueadas or (vizinho, nome) in arestas_bloqueadas
        ):
            continue
        resultado.append((vizinho, distancia))
    return resultado


def bfs(origem):
    """Busca em largura: percorre a rede por camadas (fila FIFO)."""
    if origem not in GRAFO or not operando(origem):
        return []
    fila = [origem]
    visitados = [origem]
    ordem = []
    while fila:
        atual = fila.pop(0)
        ordem.append(atual)
        for vizinho, distancia in vizinhos_ativos(atual):
            if vizinho not in visitados:
                visitados.append(vizinho)
                fila.append(vizinho)
    return ordem


def dfs(origem):
    """Busca em profundidade iterativa, usando uma pilha (LIFO)."""
    if origem not in GRAFO or not operando(origem):
        return []
    pilha = [origem]
    visitados = []
    while pilha:
        atual = pilha.pop()
        if atual not in visitados:
            visitados.append(atual)
            # A inversão mantém uma ordem de visita previsível.
            for vizinho, distancia in reversed(vizinhos_ativos(atual)):
                if vizinho not in visitados:
                    pilha.append(vizinho)
    return visitados


def dijkstra(origem, destino, arestas_bloqueadas=None):
    """Menor caminho (em metros) em grafo ponderado com pesos não negativos."""
    if origem not in GRAFO or destino not in GRAFO:
        return None, float("inf")
    if not operando(origem) or not operando(destino):
        return None, float("inf")

    distancias = {}
    anteriores = {}
    nao_visitados = []
    for nome in NOMES:
        if operando(nome):
            distancias[nome] = float("inf")
            anteriores[nome] = None
            nao_visitados.append(nome)
    distancias[origem] = 0

    while nao_visitados:
        # Escolhe o vértice ainda não finalizado com menor distância conhecida.
        atual = min(nao_visitados, key=lambda nome: distancias[nome])
        nao_visitados.remove(atual)

        if distancias[atual] == float("inf"):
            break
        if atual == destino:
            break

        # Relaxamento das arestas.
        for vizinho, peso in vizinhos_ativos(atual, arestas_bloqueadas):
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


def arestas_do_caminho(caminho):
    """Converte um caminho [A, B, C] na lista de conexões [(A, B), (B, C)]."""
    return [(caminho[i], caminho[i + 1]) for i in range(len(caminho) - 1)]


def rota_alternativa(origem, destino):
    """Menor rota que não usa nenhuma conexão da rota principal."""
    principal, distancia = dijkstra(origem, destino)
    if not principal or len(principal) < 2:
        return principal, distancia, None, float("inf")
    alternativa, dist_alt = dijkstra(origem, destino, arestas_do_caminho(principal))
    return principal, distancia, alternativa, dist_alt


def componentes_conexas():
    """Agrupa os módulos em operação em componentes, usando DFS."""
    visitados = []
    componentes = []
    for nome in NOMES:
        if operando(nome) and nome not in visitados:
            componente = dfs(nome)
            componentes.append(componente)
            visitados.extend(componente)
    return componentes


def contar_componentes(removido=None, aresta_removida=None):
    """
    Conta quantos grupos separados a rede em operação forma (BFS),
    simulando a falha de um módulo ou de uma conexão.
    """
    ativos = [n for n in NOMES if operando(n) and n != removido]
    bloqueadas = [aresta_removida] if aresta_removida else None
    visitados = []
    grupos = 0
    for inicio in ativos:
        if inicio in visitados:
            continue
        grupos += 1
        fila = [inicio]
        visitados.append(inicio)
        while fila:
            atual = fila.pop(0)
            for vizinho, distancia in vizinhos_ativos(atual, bloqueadas):
                if vizinho != removido and vizinho not in visitados:
                    visitados.append(vizinho)
                    fila.append(vizinho)
    return grupos


def conexoes_criticas():
    """Uma conexão é crítica se sua remoção aumentar o número de grupos separados."""
    base = contar_componentes()
    criticas = []
    for origem, destino, distancia in CONEXOES:
        if not (operando(origem) and operando(destino)):
            continue
        if contar_componentes(aresta_removida=(origem, destino)) > base:
            criticas.append((origem, destino, distancia))
    return criticas


def modulos_criticos():
    """Um módulo é crítico se sua falha separar a rede (ponto de articulação)."""
    base = contar_componentes()
    criticos = []
    for nome in NOMES:
        if not operando(nome):
            continue
        if contar_componentes(removido=nome) > base:
            criticos.append(nome)
    return criticos


def distancia_ao_armazenamento(nome):
    """Distância (m) da menor rota entre o armazenamento e o módulo."""
    caminho, distancia = dijkstra(ORIGEM_ENERGIA, nome)
    return caminho, distancia


# ----------------------------------------------------------------------
# 3. MODELAGEM: PERDA NA DISTRIBUIÇÃO E OTIMIZAÇÃO (CÁLCULO DIFERENCIAL)
# ----------------------------------------------------------------------

def perda_rota(energia, distancia):
    """
    Perda na distribuição: P(E, d) = R * d * E².
    E = energia enviada pela rota (kWh/dia); d = comprimento da rota (m).
    A perda cresce com o quadrado da energia (efeito Joule) e com a distância.
    """
    return R_PERDA * distancia * energia * energia


def perda_total_divisao(x, energia, d1, d2):
    """L(x) = R*d1*x² + R*d2*(E - x)²: x vai pela rota 1 e o resto pela rota 2."""
    return perda_rota(x, d1) + perda_rota(energia - x, d2)


def derivada_perda(x, energia, d1, d2):
    """L'(x) = 2*R*d1*x - 2*R*d2*(E - x)."""
    return 2 * R_PERDA * d1 * x - 2 * R_PERDA * d2 * (energia - x)


def otimizar_divisao(destino):
    """
    Encontra a divisão de energia entre a rota principal e a alternativa
    que minimiza a perda. Igualando L'(x) = 0: x* = E * d2 / (d1 + d2).
    Como L''(x) = 2R(d1 + d2) > 0, o ponto crítico é um mínimo.
    """
    energia = MODULOS[destino]["consumo"]
    rota1, d1, rota2, d2 = rota_alternativa(ORIGEM_ENERGIA, destino)
    if not rota1 or not rota2:
        return None

    x_otimo = energia * d2 / (d1 + d2)

    # Conferência computacional: busca discreta em passos de 0,1 kWh.
    melhor_x = 0.0
    menor_perda = perda_total_divisao(0.0, energia, d1, d2)
    passos = int(energia * 10)
    for i in range(passos + 1):
        x = i / 10.0
        perda = perda_total_divisao(x, energia, d1, d2)
        if perda < menor_perda:
            menor_perda = perda
            melhor_x = x

    return {
        "destino": destino,
        "energia": energia,
        "rota1": rota1, "d1": d1,
        "rota2": rota2, "d2": d2,
        "x_otimo": x_otimo,
        "perda_otima": perda_total_divisao(x_otimo, energia, d1, d2),
        "perda_rota_unica": perda_rota(energia, d1),
        "x_busca": melhor_x,
        "derivada_no_otimo": derivada_perda(x_otimo, energia, d1, d2),
        "segunda_derivada": 2 * R_PERDA * (d1 + d2),
    }


# ----------------------------------------------------------------------
# 4. REGRESSÃO LINEAR MÚLTIPLA - PREVISÃO DO CONSUMO
# ----------------------------------------------------------------------

# Base de reserva, usada apenas se o arquivo CSV não for encontrado.
# (temperatura interna, tripulantes, índice agrícola, consumo diário em kWh)
DADOS_RESERVA = [
    (18, 4, 35, 690), (19, 5, 40, 725), (20, 5, 50, 748), (21, 6, 45, 770),
    (22, 6, 55, 795), (23, 7, 60, 835), (24, 7, 65, 850), (25, 8, 70, 890),
    (20, 4, 75, 790), (22, 5, 80, 830), (24, 6, 85, 870), (26, 8, 90, 930),
]

PASTA_PROGRAMA = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_HISTORICO = os.path.join(
    PASTA_PROGRAMA, "arquivos_auxiliares", "historico_consumo_simulado.csv"
)


def carregar_historico():
    """Lê o histórico do CSV (lista de tuplas). Usa a base de reserva se falhar."""
    dados = []
    try:
        with open(ARQUIVO_HISTORICO, "r", encoding="utf-8-sig") as arquivo:
            linhas = arquivo.read().splitlines()
        for linha in linhas[1:]:  # a primeira linha é o cabeçalho
            if not linha.strip():
                continue
            t, p, a, c = linha.split(",")
            dados.append((float(t), float(p), float(a), float(c)))
    except (OSError, ValueError):
        return DADOS_RESERVA, "base interna de reserva (CSV não encontrado ou inválido)"
    if len(dados) < 5:
        return DADOS_RESERVA, "base interna de reserva (CSV com poucos registros)"
    return dados, "arquivos_auxiliares/historico_consumo_simulado.csv"


DADOS_HISTORICOS, FONTE_HISTORICO = carregar_historico()


def resolver_sistema(matriz, vetor):
    """Resolve sistema linear por eliminação de Gauss-Jordan com pivoteamento."""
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
    """Ajusta Y = b0 + b1*T + b2*tripulantes + b3*agricultura (mínimos quadrados)."""
    X = []
    Y = []
    for temperatura, tripulantes, agricultura, consumo in DADOS_HISTORICOS:
        X.append([1.0, temperatura, tripulantes, agricultura])
        Y.append(float(consumo))

    # Monta X^T X e X^T Y.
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
# 5. REGRESSÃO LOGÍSTICA - CLASSIFICAÇÃO DE RISCO ENERGÉTICO
# ----------------------------------------------------------------------

# Cada amostra: (percentual_bateria, razao_consumo_geracao, falhas_criticas, risco)
# Base didática simulada. Risco = 1 representa cenário que exige atenção.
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
RAZAO_MAXIMA_TREINO = max(amostra[1] for amostra in DADOS_RISCO)


def sigmoide(z):
    if z < -60:
        return 0.0
    if z > 60:
        return 1.0
    return 1.0 / (1.0 + math.exp(-z))


def treinar_logistica():
    """
    Treinamento por gradiente descendente, minimizando a entropia cruzada.
    A bateria é dividida por 100 para ficar na mesma escala das demais variáveis.
    Uma pequena penalização (0,001) evita coeficientes muito grandes.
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


BETAS_RISCO = treinar_logistica()  # treinado uma vez, na abertura do programa


def classificar_risco(bateria, razao, falhas):
    x = [1.0, bateria / 100.0, razao, float(falhas)]
    z = sum(BETAS_RISCO[i] * x[i] for i in range(4))
    probabilidade = sigmoide(z)
    classe = 1 if probabilidade >= 0.5 else 0
    return probabilidade, classe


def metricas_logistica():
    vp = vn = fp = fn = 0
    for bateria, razao, falhas, real in DADOS_RISCO:
        p, previsto = classificar_risco(bateria, razao, falhas)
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
# 6. EFICIÊNCIA OPERACIONAL DA REDE
# ----------------------------------------------------------------------

def indicadores_eficiencia():
    """Calcula os indicadores de desempenho da rede no estado atual."""
    ativos = [n for n in NOMES if operando(n)]
    alcancados = bfs(ORIGEM_ENERGIA)
    distancias = []
    energia_entregue = 0.0
    perda_total = 0.0
    sem_rota = []
    for nome in ativos:
        if nome == ORIGEM_ENERGIA:
            continue
        caminho, distancia = dijkstra(ORIGEM_ENERGIA, nome)
        if caminho is None:
            sem_rota.append(nome)
            continue
        distancias.append(distancia)
        energia_entregue += MODULOS[nome]["consumo"]
        perda_total += perda_rota(MODULOS[nome]["consumo"], distancia)

    conexoes_ativas = [c for c in CONEXOES if operando(c[0]) and operando(c[1])]
    comprimento_rede = sum(c[2] for c in conexoes_ativas)
    # Ligações redundantes = arestas além do mínimo necessário (V - 1).
    redundantes = len(conexoes_ativas) - (len(alcancados) - 1) if alcancados else 0
    eficiencia = (energia_entregue / (energia_entregue + perda_total)
                  if energia_entregue else 0)
    return {
        "ativos": len(ativos),
        "alcancados": len(alcancados),
        "sem_rota": sem_rota,
        "distancia_media": sum(distancias) / len(distancias) if distancias else 0,
        "distancia_maxima": max(distancias) if distancias else 0,
        "comprimento_rede": comprimento_rede,
        "redundantes": redundantes,
        "perda_total": perda_total,
        "eficiencia": eficiencia,
        "conexoes_criticas": len(conexoes_criticas()),
        "modulos_criticos": len(modulos_criticos()),
    }


# ----------------------------------------------------------------------
# 7. SIMULAÇÃO INTEGRADA E REDE INTELIGENTE (SMART GRID)
# ----------------------------------------------------------------------

CENARIOS = {
    "1": ("Operação padrão", 1.00),
    "2": ("Tempestade de poeira (geração solar cai 60%)", 0.40),
}


def plano_corte_cargas(deficit):
    """
    Rede inteligente: adia cargas flexíveis, da menor para a maior prioridade,
    até cobrir o déficit ou esgotar o que pode ser adiado. Vitais não são cortados.
    """
    plano = []
    restante = deficit
    flexiveis = sorted(CARGA_FLEXIVEL, key=lambda n: MODULOS[n]["prioridade"])
    for nome in flexiveis:
        if restante <= 0 or not operando(nome):
            continue
        maximo = MODULOS[nome]["consumo"] * CARGA_FLEXIVEL[nome]
        corte = min(maximo, restante)
        plano.append((nome, corte))
        restante -= corte
    return plano, sum(c for n, c in plano)


def simular_operacao(geracao, bateria, temperatura, tripulantes, agricultura, titulo):
    consumo_base, betas, mse, mae, r2 = prever_consumo(temperatura, tripulantes, agricultura)

    # Módulos em manutenção ficam desligados e não consomem energia.
    desligados = [n for n in NOMES if MODULOS[n]["status"] == "Em manutenção"]
    consumo = consumo_base - sum(MODULOS[n]["consumo"] for n in desligados)
    em_alerta = [n for n in NOMES if MODULOS[n]["status"] == "Em alerta"]
    vitais_parados = [n for n in desligados if MODULOS[n]["prioridade"] == 5]
    falhas = len(em_alerta) + len(vitais_parados)

    saldo = geracao - consumo
    percentual_bateria = bateria / CAPACIDADE_BATERIA_KWH * 100.0
    razao = consumo / geracao if geracao > 0 else 9.99

    print("\n========== SIMULAÇÃO: {} ==========".format(titulo.upper()))
    print("Consumo previsto pela regressão: {:.2f} kWh/dia".format(consumo_base))
    if desligados:
        print("Módulos em manutenção (desligados): {}".format(", ".join(desligados)))
        print("Consumo considerado: {:.2f} kWh/dia".format(consumo))
    print("Geração solar: {:.2f} kWh/dia".format(geracao))
    print("Bateria: {:.0f} kWh ({:.0f}% da capacidade)".format(bateria, percentual_bateria))
    print("Saldo diário (geração - consumo): {:.2f} kWh".format(saldo))
    if saldo < 0:
        print("Autonomia estimada da bateria: {:.2f} dias".format(bateria / abs(saldo)))
    else:
        print("A geração diária cobre o consumo previsto.")

    prob, classe = classificar_risco(percentual_bateria, razao, falhas)
    print("Probabilidade estimada de risco: {:.1f}%".format(prob * 100))
    if razao > RAZAO_MAXIMA_TREINO:
        print("Obs.: consumo/geração = {:.2f}, acima do maior valor da base de treino "
              "({:.2f}); a probabilidade é uma extrapolação.".format(razao, RAZAO_MAXIMA_TREINO))
    for nome in vitais_parados:
        print("ATENÇÃO: módulo vital em manutenção: {}.".format(nome))
    for nome in em_alerta:
        print("ATENÇÃO: módulo em alerta: {}.".format(nome))

    if classe == 1 or saldo < 0:
        print("CLASSIFICAÇÃO: ALERTA ENERGÉTICO." if classe == 1
              else "CLASSIFICAÇÃO: DÉFICIT DE ENERGIA.")
        if saldo < 0:
            plano, total_corte = plano_corte_cargas(-saldo)
            print("\nRede inteligente - cargas flexíveis que podem ser adiadas:")
            for nome, corte in plano:
                print("- {}: adiar {:.1f} kWh/dia".format(nome, corte))
            novo_saldo = saldo + total_corte
            print("Novo saldo após o ajuste: {:.2f} kWh/dia".format(novo_saldo))
            if novo_saldo < 0:
                print("Nova autonomia: {:.2f} dias (antes: {:.2f} dias)".format(
                    bateria / abs(novo_saldo), bateria / abs(saldo)))
            else:
                print("Com o ajuste, a geração passa a cobrir o consumo.")
        print("Preservar oxigênio, suporte médico, habitação, controle, "
              "armazenamento e comunicação.")
        print("A decisão final cabe à equipe (o sistema só recomenda).")
    else:
        print("CLASSIFICAÇÃO: OPERAÇÃO NORMAL.")
        print("Manter monitoramento e registrar novas medições.")

    print("\nPrioridades de sobrevivência:")
    for nome in sorted(MODULOS, key=lambda n: MODULOS[n]["prioridade"], reverse=True):
        print("- {} (prioridade {}, {})".format(
            nome, MODULOS[nome]["prioridade"], MODULOS[nome]["status"]))


# ----------------------------------------------------------------------
# 8. COMPARAÇÃO DE CENÁRIOS: COMO OS RESULTADOS MUDAM AS DECISÕES
# ----------------------------------------------------------------------

# Cada cenário é uma tupla fixa:
# (nome, geração kWh/dia, tripulantes, {módulo: status temporário})
CENARIOS_COMPARACAO = [
    ("A - Operação padrão", GERACAO_SOLAR_KWH_DIA, 6, {}),
    ("B - Tempestade de poeira", GERACAO_SOLAR_KWH_DIA * 0.40, 6, {}),
    ("C - Tripulação cresce para 8", GERACAO_SOLAR_KWH_DIA, 8, {}),
    ("D - Centro de Controle em manutenção", GERACAO_SOLAR_KWH_DIA, 6,
     {"Centro de Controle": "Em manutenção"}),
    ("E - Tempestade + oxigênio em alerta", GERACAO_SOLAR_KWH_DIA * 0.40, 6,
     {"Produção de Oxigênio": "Em alerta"}),
]


def estado_padrao(mudancas):
    """Todos os módulos ativos, exceto as mudanças do cenário."""
    estado = {nome: "Ativo" for nome in NOMES}
    estado.update(mudancas)
    return estado


def com_status(mudancas, funcao):
    """Aplica status temporários, executa a função e restaura o estado."""
    originais = {m: MODULOS[m]["status"] for m in mudancas}
    for modulo, status in mudancas.items():
        MODULOS[modulo]["status"] = status
    try:
        return funcao()
    finally:
        for modulo, status in originais.items():
            MODULOS[modulo]["status"] = status


def avaliar_cenario(geracao, bateria, temperatura, tripulantes, agricultura):
    """
    Versão de cálculo (sem impressão) da simulação integrada.
    Retorna os números do cenário e a ação recomendada que deles resulta.
    """
    consumo_base = prever_consumo(temperatura, tripulantes, agricultura)[0]
    desligados = [n for n in NOMES if MODULOS[n]["status"] == "Em manutenção"]
    consumo = consumo_base - sum(MODULOS[n]["consumo"] for n in desligados)
    em_alerta = [n for n in NOMES if MODULOS[n]["status"] == "Em alerta"]
    vitais_parados = [n for n in desligados if MODULOS[n]["prioridade"] == 5]
    falhas = len(em_alerta) + len(vitais_parados)

    saldo = geracao - consumo
    razao = consumo / geracao if geracao > 0 else 9.99
    prob, classe = classificar_risco(bateria / CAPACIDADE_BATERIA_KWH * 100.0, razao, falhas)
    autonomia = bateria / abs(saldo) if saldo < 0 else None

    plano, total_corte = ([], 0.0)
    if saldo < 0:
        plano, total_corte = plano_corte_cargas(-saldo)
    novo_saldo = saldo + total_corte

    rota_med, dist_med = dijkstra(ORIGEM_ENERGIA, "Suporte Médico")
    eficiencia = indicadores_eficiencia()["eficiencia"] * 100

    # Regras de decisão: cada resultado numérico leva a uma ação diferente.
    acoes = []
    if saldo < 0:
        acoes.append("adiar {:.0f} kWh/dia de cargas flexíveis".format(total_corte))
        if novo_saldo < 0:
            acoes.append("racionar: autonomia de {:.1f} dias".format(bateria / abs(novo_saldo)))
    if em_alerta:
        acoes.append("inspecionar " + ", ".join(em_alerta))
    if vitais_parados:
        acoes.append("rota alternativa e reparo prioritário de " + ", ".join(vitais_parados))
    if 0 <= saldo < 0.05 * geracao:
        acoes.append("margem abaixo de 5%: ampliar a geração antes de expandir a colônia")
    if classe == 1 and saldo >= 0:
        acoes.append("monitorar risco de perto")
    if not acoes:
        acoes.append("operação normal; seguir monitorando")

    return {
        "consumo": consumo, "geracao": geracao, "saldo": saldo,
        "autonomia": autonomia, "prob": prob, "classe": classe,
        "corte": total_corte, "novo_saldo": novo_saldo,
        "rota_med": rota_med, "dist_med": dist_med,
        "eficiencia": eficiencia, "acoes": acoes,
    }


def comparar_cenarios():
    """Executa todos os cenários lado a lado e restaura o estado original."""
    print("\nCOMPARAÇÃO DE CENÁRIOS OPERACIONAIS")
    print("Base comum: bateria 900 kWh, temperatura 22 °C, índice agrícola 65.")
    print("Todos os cenários partem da rede padrão (todos os módulos ativos).")
    resultados = []
    for nome, geracao, tripulantes, mudancas in CENARIOS_COMPARACAO:
        r = com_status(estado_padrao(mudancas), lambda: avaliar_cenario(
            geracao, BATERIA_ATUAL_KWH, TEMPERATURA_INTERNA, tripulantes, INDICE_AGRICOLA))
        resultados.append((nome, r))

    print("\n{:<38}{:>9}{:>9}{:>9}{:>10}{:>8}".format(
        "Cenário", "Consumo", "Geração", "Saldo", "Autonomia", "Risco"))
    for nome, r in resultados:
        autonomia = "{:.1f} d".format(r["autonomia"]) if r["autonomia"] else "-"
        print("{:<38}{:>9.0f}{:>9.0f}{:>9.0f}{:>10}{:>7.0f}%".format(
            nome, r["consumo"], r["geracao"], r["saldo"], autonomia, r["prob"] * 100))

    print("\nCálculo e decisão em cada cenário:")
    for nome, r in resultados:
        print("\n{}".format(nome))
        print("  saldo = geração - consumo = {:.0f} - {:.0f} = {:.0f} kWh/dia".format(
            r["geracao"], r["consumo"], r["saldo"]))
        if r["autonomia"]:
            print("  autonomia = bateria / déficit = 900 / {:.0f} = {:.1f} dias".format(
                -r["saldo"], r["autonomia"]))
            print("  após adiar cargas flexíveis: saldo {:.0f} kWh/dia".format(r["novo_saldo"]))
        print("  rota de energia até o Suporte Médico: {} ({} m)".format(
            " -> ".join(r["rota_med"]) if r["rota_med"] else "sem rota", r["dist_med"]))
        print("  eficiência da distribuição: {:.2f}%".format(r["eficiencia"]))
        print("  AÇÃO RECOMENDADA: {}.".format("; ".join(r["acoes"])))
    print("\nO estado original dos módulos foi restaurado após a comparação.")


# ----------------------------------------------------------------------
# 9. DEMONSTRAÇÃO DAS OPERAÇÕES DAS ESTRUTURAS DE DADOS
# ----------------------------------------------------------------------

def demonstrar_estruturas():
    """Mostra, passo a passo, cada estrutura sendo usada pelo sistema."""
    print("\nOPERAÇÕES DAS ESTRUTURAS DE DADOS")

    print("\n1) TUPLA - cadastro fixo do módulo (imutável)")
    registro = MODULOS_FIXOS[6]
    print("   MODULOS_FIXOS[6] = {}".format(registro))
    print("   Leitura por posição: nome = registro[0] -> {}; prioridade = registro[2] -> {}".format(
        registro[0], registro[2]))
    try:
        registro[2] = 1
    except TypeError:
        print("   Tentativa de alterar a prioridade: recusada (TypeError).")
        print("   Por isso o cadastro fixo fica em tuplas: ninguém altera por engano.")

    print("\n2) DICIONÁRIO - consulta direta pela chave")
    print("   MODULOS['Suporte Médico']['status'] -> {}".format(
        MODULOS["Suporte Médico"]["status"]))
    status_original = MODULOS["Suporte Médico"]["status"]
    MODULOS["Suporte Médico"]["status"] = "Em alerta"
    print("   Atualização: MODULOS['Suporte Médico']['status'] = 'Em alerta' -> {}".format(
        MODULOS["Suporte Médico"]["status"]))
    MODULOS["Suporte Médico"]["status"] = status_original
    print("   Restaurado para '{}'. Sem percorrer a lista: o acesso é pela chave.".format(
        status_original))

    print("\n3) LISTA - conjunto de conexões (inserir e remover)")
    conexoes = list(CONEXOES)  # cópia: a rede real não é alterada
    print("   len(CONEXOES) = {}".format(len(conexoes)))
    nova = ("Laboratório Científico", "Suporte Médico", 35)
    conexoes.append(nova)
    print("   append({}) -> {} conexões".format(nova, len(conexoes)))
    conexoes.remove(nova)
    print("   remove(...) -> {} conexões (projeto avaliado e descartado)".format(len(conexoes)))

    print("\n4) LISTA DE ADJACÊNCIA - vizinhos de um módulo")
    for vizinho, distancia in GRAFO["Centro de Controle"]:
        print("   Centro de Controle -> {} ({} m)".format(vizinho, distancia))

    print("\n5) MATRIZ - relação entre módulos por linha e coluna")
    i = NOMES.index("Habitação")
    j = NOMES.index("Suporte Médico")
    print("   MATRIZ[{}][{}] (Habitação, Suporte Médico) = {} m".format(i, j, MATRIZ[i][j]))
    print("   MATRIZ[{}][{}] (Suporte Médico, Habitação) = {} m -> matriz simétrica".format(
        j, i, MATRIZ[j][i]))
    grau = sum(1 for valor in MATRIZ[i] if valor > 0)
    print("   Grau da Habitação (valores > 0 na linha {}) = {} conexões".format(i, grau))

    print("\n6) FILA (BFS) e PILHA (DFS) - passo a passo a partir do armazenamento")
    fila = [ORIGEM_ENERGIA]
    visitados = [ORIGEM_ENERGIA]
    passo = 1
    while fila and passo <= 3:
        atual = fila.pop(0)
        for vizinho, distancia in vizinhos_ativos(atual):
            if vizinho not in visitados:
                visitados.append(vizinho)
                fila.append(vizinho)
        print("   BFS passo {}: sai '{}' da frente da fila; fila = {}".format(passo, atual, fila))
        passo += 1
    pilha = [ORIGEM_ENERGIA]
    vistos = []
    passo = 1
    while pilha and passo <= 3:
        atual = pilha.pop()
        if atual in vistos:
            continue
        vistos.append(atual)
        for vizinho, distancia in reversed(vizinhos_ativos(atual)):
            if vizinho not in vistos:
                pilha.append(vizinho)
        print("   DFS passo {}: sai '{}' do topo da pilha; pilha = {}".format(passo, atual, pilha))
        passo += 1
    print("   Nomes repetidos na pilha são descartados quando saem e já foram visitados.")


# ----------------------------------------------------------------------
# 10. TESTES AUTOMÁTICOS COM DIFERENTES SITUAÇÕES OPERACIONAIS
# ----------------------------------------------------------------------

def executar_testes():
    """Cada teste descreve uma situação operacional e o resultado esperado."""
    def teste_rota_padrao():
        caminho, distancia = dijkstra(ORIGEM_ENERGIA, "Suporte Médico")
        return distancia == 60

    def teste_rota_desvia_manutencao():
        caminho, distancia = dijkstra(ORIGEM_ENERGIA, "Suporte Médico")
        return caminho is not None and "Habitação" not in caminho and distancia == 60

    def teste_bfs_completa():
        return len(bfs(ORIGEM_ENERGIA)) == len(NOMES)

    def teste_isolamento():
        # Sem Habitação, Centro de Controle e Comunicação, o Suporte Médico fica isolado.
        caminho, distancia = dijkstra(ORIGEM_ENERGIA, "Suporte Médico")
        return caminho is None and contar_componentes() == 2

    def teste_conexao_critica():
        # A rede tem rotas redundantes: retirar a Agricultura não cria ponto único de falha.
        return conexoes_criticas() == []

    def teste_otimizacao():
        r = otimizar_divisao("Produção de Oxigênio")
        return r is not None and abs(r["x_otimo"] - r["x_busca"]) <= 0.1 \
            and r["perda_otima"] < r["perda_rota_unica"]

    def teste_vitais_preservados():
        plano, total = plano_corte_cargas(1000)
        return all(MODULOS[nome]["prioridade"] < 5 for nome, corte in plano)

    def teste_tempestade_alerta():
        r = avaliar_cenario(GERACAO_SOLAR_KWH_DIA * 0.40, BATERIA_ATUAL_KWH, TEMPERATURA_INTERNA, 6, INDICE_AGRICOLA)
        return r["saldo"] < 0 and r["classe"] == 1

    def teste_padrao_normal():
        r = avaliar_cenario(GERACAO_SOLAR_KWH_DIA, BATERIA_ATUAL_KWH, TEMPERATURA_INTERNA, 6, INDICE_AGRICOLA)
        return r["acoes"] == ["operação normal; seguir monitorando"]

    testes = [
        ("Rota padrão até o Suporte Médico tem 60 m", {}, teste_rota_padrao),
        ("Habitação em manutenção: a rota desvia e mantém 60 m",
         {"Habitação": "Em manutenção"}, teste_rota_desvia_manutencao),
        ("BFS alcança os 8 módulos na rede completa", {}, teste_bfs_completa),
        ("Três módulos em manutenção isolam o Suporte Médico",
         {"Habitação": "Em manutenção", "Centro de Controle": "Em manutenção",
          "Comunicação": "Em manutenção"}, teste_isolamento),
        ("Agricultura em manutenção: nenhuma conexão vira crítica",
         {"Agricultura": "Em manutenção"}, teste_conexao_critica),
        ("Otimização: x* da derivada = busca computacional", {}, teste_otimizacao),
        ("Corte de cargas nunca atinge módulos vitais", {}, teste_vitais_preservados),
        ("Tempestade de poeira gera déficit e alerta", {}, teste_tempestade_alerta),
        ("Operação padrão não dispara ações de emergência", {}, teste_padrao_normal),
    ]

    print("\nTESTES AUTOMÁTICOS DO SIGIC")
    aprovados = 0
    for descricao, mudancas, funcao in testes:
        ok = com_status(estado_padrao(mudancas), funcao)
        aprovados += 1 if ok else 0
        print("[{}] {}".format("OK" if ok else "FALHOU", descricao))
    print("\n{} de {} testes aprovados.".format(aprovados, len(testes)))
    return aprovados, len(testes)


# ----------------------------------------------------------------------
# 11. MENU DO TERMINAL
# ----------------------------------------------------------------------

def ler_numero(mensagem, minimo, maximo, inteiro=True):
    """Lê um número dentro do intervalo; retorna None se for inválido."""
    texto = input(mensagem).strip().replace(",", ".")
    try:
        valor = int(texto) if inteiro else float(texto)
    except ValueError:
        print("Digite um número válido.")
        return None
    if valor < minimo or valor > maximo:
        print("Valor fora do intervalo permitido ({} a {}).".format(minimo, maximo))
        return None
    return valor


def escolher_modulo(titulo):
    print("\n{}".format(titulo))
    for i, nome in enumerate(NOMES, 1):
        print("{}. {} [{}]".format(i, nome, MODULOS[nome]["status"]))
    escolha = ler_numero("Escolha o número do módulo: ", 1, len(NOMES))
    if escolha is None:
        return None
    return NOMES[escolha - 1]


def mostrar_rede():
    print("\nREDE DA AURORA SIGER (lista de adjacência, distâncias em metros)")
    for nome in NOMES:
        vizinhos = []
        for destino, distancia in GRAFO[nome]:
            vizinhos.append("{} [{} m]".format(destino, distancia))
        marca = "" if operando(nome) else "  (EM MANUTENÇÃO - fora da rede)"
        print("\n{}{} -> {}".format(nome, marca, ", ".join(vizinhos)))


def consultar_modulo():
    nome = escolher_modulo("MÓDULOS DISPONÍVEIS")
    if nome is None:
        return
    dados = MODULOS[nome]
    print("\n{}".format(nome.upper()))
    print("Consumo: {} kWh/dia".format(dados["consumo"]))
    print("Prioridade: {}/5".format(dados["prioridade"]))
    if nome == ORIGEM_ENERGIA:
        print("Capacidade de armazenamento: {} kWh".format(dados["capacidade"]))
    else:
        print("Capacidade de armazenamento: {} (valor de referência)".format(dados["capacidade"]))
    print("Necessidade de comunicação: {}".format(dados["comunicacao"]))
    print("Status: {}".format(dados["status"]))
    print("Conexões: {}".format(", ".join(
        "{} ({} m)".format(v, d) for v, d in GRAFO[nome])))
    if nome != ORIGEM_ENERGIA:
        caminho, distancia = distancia_ao_armazenamento(nome)
        if caminho:
            print("Distância até o armazenamento: {} m ({})".format(
                distancia, " -> ".join(caminho)))
        else:
            print("Sem rota de energia a partir do armazenamento no momento.")


def executar_rotas():
    destino = escolher_modulo("DESTINO DA ENERGIA (origem: Armazenamento de Energia)")
    if destino is None:
        return
    if destino == ORIGEM_ENERGIA:
        print("O destino escolhido é a própria origem da energia.")
        return
    caminho, distancia, alternativa, dist_alt = rota_alternativa(ORIGEM_ENERGIA, destino)
    if not caminho:
        print("Não existe caminho disponível (verifique módulos em manutenção).")
        return
    print("\nMenor rota de distribuição (Dijkstra):")
    print(" -> ".join(caminho))
    print("Distância total: {} m".format(distancia))
    if alternativa:
        print("Rota alternativa sem repetir conexões: {} ({} m)".format(
            " -> ".join(alternativa), dist_alt))
    elif len(caminho) > 1:
        print("Não há rota alternativa independente: a rota principal é crítica.")


def mostrar_criticos():
    criticas = conexoes_criticas()
    modulos = modulos_criticos()
    print("\nANÁLISE DE PONTOS CRÍTICOS")
    if not criticas:
        print("Conexões: nenhuma conexão isolada desconecta a rede.")
    else:
        for origem, destino, distancia in criticas:
            print("CONEXÃO CRÍTICA: {} <-> {} ({} m)".format(origem, destino, distancia))
    if not modulos:
        print("Módulos: a falha de um único módulo não separa a rede.")
    else:
        for nome in modulos:
            print("MÓDULO CRÍTICO: {} (sua falha separa a rede)".format(nome))
    componentes = componentes_conexas()
    print("Componentes conexas entre os módulos em operação: {}".format(len(componentes)))
    if len(componentes) > 1:
        for comp in componentes:
            print("- {}".format(", ".join(comp)))


def mostrar_matriz():
    siglas = ["CC", "AE", "HAB", "AGR", "LAB", "COM", "MED", "O2"]
    print("\nMATRIZ DE ADJACÊNCIA (distância em metros; 0 = sem conexão)")
    print("     " + "".join("{:>5}".format(s) for s in siglas))
    for sigla, linha in zip(siglas, MATRIZ):
        print("{:<5}".format(sigla) + "".join("{:>5}".format(v) for v in linha))
    print("\nLegenda: " + "; ".join(
        "{} = {}".format(s, n) for s, n in zip(siglas, NOMES)))


def mostrar_modelos():
    consumo, betas, mse, mae, r2 = prever_consumo(
        TEMPERATURA_INTERNA, TRIPULANTES, INDICE_AGRICOLA
    )
    print("\n1) REGRESSÃO LINEAR MÚLTIPLA - previsão do consumo")
    print("Dados: {} ({} registros)".format(FONTE_HISTORICO, len(DADOS_HISTORICOS)))
    print("Y = b0 + b1*T + b2*tripulantes + b3*índice agrícola")
    print("Coeficientes:", [round(b, 4) for b in betas])
    print("Previsão para T=22, 6 tripulantes, índice 65: {:.2f} kWh/dia".format(consumo))
    print("MSE: {:.4f} | MAE: {:.4f} | R²: {:.4f}".format(mse, mae, r2))
    print("Cada tripulante a mais acrescenta cerca de {:.1f} kWh/dia.".format(betas[2]))

    print("\n2) PERDA NA DISTRIBUIÇÃO E OTIMIZAÇÃO (cálculo diferencial)")
    print("P(E, d) = R * d * E²   (R = {})".format(R_PERDA))
    print("L(x) = R*d1*x² + R*d2*(E - x)²   L'(x) = 2R*d1*x - 2R*d2*(E - x)")
    resultado = otimizar_divisao("Produção de Oxigênio")
    if resultado is None:
        print("Não há duas rotas disponíveis para a Produção de Oxigênio.")
    else:
        r = resultado
        print("Destino: {} ({} kWh/dia)".format(r["destino"], r["energia"]))
        print("Rota 1: {} ({} m)".format(" -> ".join(r["rota1"]), r["d1"]))
        print("Rota 2: {} ({} m)".format(" -> ".join(r["rota2"]), r["d2"]))
        print("Divisão ótima: {:.1f} kWh pela rota 1 e {:.1f} kWh pela rota 2".format(
            r["x_otimo"], r["energia"] - r["x_otimo"]))
        print("Busca computacional (passo 0,1 kWh) encontrou x = {:.1f}".format(r["x_busca"]))
        print("L'(x*) = {:.6f} | L''(x) = {:.6f} > 0, portanto é um mínimo".format(
            r["derivada_no_otimo"], r["segunda_derivada"]))
        reducao = (1 - r["perda_otima"] / r["perda_rota_unica"]) * 100
        print("Perda só pela rota 1: {:.3f} kWh/dia | perda com a divisão: {:.3f} kWh/dia "
              "({:.1f}% menor)".format(r["perda_rota_unica"], r["perda_otima"], reducao))

    vp, vn, fp, fn, ac, pr, re, f1 = metricas_logistica()
    print("\n3) REGRESSÃO LOGÍSTICA - classificação de risco")
    print("Matriz de confusão: VP={}, VN={}, FP={}, FN={}".format(vp, vn, fp, fn))
    print("Acurácia: {:.3f} | Precisão: {:.3f} | Recall: {:.3f} | F1: {:.3f}".format(
        ac, pr, re, f1))


def menu_simulacao():
    print("\nCENÁRIOS DE SIMULAÇÃO")
    print("1 - Operação padrão")
    print("2 - Tempestade de poeira (geração solar cai 60%)")
    print("3 - Cenário personalizado")
    opcao = input("Escolha o cenário: ").strip()
    if opcao in CENARIOS:
        titulo, fator = CENARIOS[opcao]
        simular_operacao(GERACAO_SOLAR_KWH_DIA * fator, BATERIA_ATUAL_KWH,
                         TEMPERATURA_INTERNA, TRIPULANTES, INDICE_AGRICOLA, titulo)
    elif opcao == "3":
        geracao = ler_numero("Geração solar (kWh/dia, 0 a 2000): ", 0, 2000, False)
        if geracao is None:
            return
        bateria = ler_numero("Energia na bateria (kWh, 0 a 1200): ", 0, 1200, False)
        if bateria is None:
            return
        tripulantes = ler_numero("Tripulantes (1 a 12): ", 1, 12)
        if tripulantes is None:
            return
        temperatura = ler_numero("Temperatura interna (°C, 15 a 30): ", 15, 30, False)
        if temperatura is None:
            return
        agricultura = ler_numero("Índice agrícola (0 a 100): ", 0, 100, False)
        if agricultura is None:
            return
        if geracao == 0:
            print("Obs.: sem geração, a razão consumo/geração foi limitada a 9,99.")
        simular_operacao(geracao, bateria, temperatura, tripulantes, agricultura,
                         "Cenário personalizado")
    else:
        print("Opção inválida.")


def alterar_status():
    nome = escolher_modulo("ALTERAR STATUS DE UM MÓDULO")
    if nome is None:
        return
    if nome == ORIGEM_ENERGIA:
        print("O armazenamento é a origem da energia e não pode sair da rede nesta simulação.")
        return
    print("Status atual: {}".format(MODULOS[nome]["status"]))
    for i, status in enumerate(STATUS_POSSIVEIS, 1):
        print("{}. {}".format(i, status))
    escolha = ler_numero("Novo status: ", 1, len(STATUS_POSSIVEIS))
    if escolha is None:
        return
    MODULOS[nome]["status"] = STATUS_POSSIVEIS[escolha - 1]
    print("{} agora está: {}.".format(nome, MODULOS[nome]["status"]))
    if MODULOS[nome]["status"] == "Em manutenção":
        print("O módulo saiu da rede: BFS, DFS, Dijkstra e análises vão desviar dele.")
        if MODULOS[nome]["prioridade"] == 5:
            print("ATENÇÃO: é um módulo vital; a manutenção deve ser curta e supervisionada.")


def mostrar_eficiencia():
    ind = indicadores_eficiencia()
    print("\nINDICADORES DE EFICIÊNCIA OPERACIONAL")
    print("Módulos em operação: {} de {}".format(ind["ativos"], len(NOMES)))
    print("Módulos alcançados a partir do armazenamento: {}".format(ind["alcancados"]))
    if ind["sem_rota"]:
        print("Sem rota de energia: {}".format(", ".join(ind["sem_rota"])))
    print("Distância média do armazenamento até os módulos: {:.1f} m".format(
        ind["distancia_media"]))
    print("Maior distância de abastecimento: {} m".format(ind["distancia_maxima"]))
    print("Comprimento total das conexões em uso: {} m".format(ind["comprimento_rede"]))
    print("Ligações redundantes (rotas de reserva): {}".format(ind["redundantes"]))
    print("Conexões críticas: {} | Módulos críticos: {}".format(
        ind["conexoes_criticas"], ind["modulos_criticos"]))
    print("Perda estimada na distribuição: {:.2f} kWh/dia".format(ind["perda_total"]))
    print("Eficiência da distribuição: {:.2f}%".format(ind["eficiencia"] * 100))


def menu():
    while True:
        print("\n" + "=" * 58)
        print(" SIGIC - AURORA SIGER")
        print("=" * 58)
        print("1  - Visualizar rede e lista de adjacência")
        print("2  - Consultar módulo")
        print("3  - Executar BFS (busca em largura)")
        print("4  - Executar DFS (busca em profundidade)")
        print("5  - Encontrar menor rota com Dijkstra")
        print("6  - Analisar conexões e módulos críticos")
        print("7  - Visualizar matriz de adjacência")
        print("8  - Executar modelos matemáticos")
        print("9  - Simular operação energética (cenários)")
        print("10 - Alterar status de um módulo")
        print("11 - Indicadores de eficiência operacional")
        print("12 - Comparar cenários e ações recomendadas")
        print("13 - Demonstrar operações das estruturas de dados")
        print("14 - Executar testes automáticos")
        print("0  - Encerrar")
        opcao = input("Selecione uma opção: ").strip()

        if opcao == "1":
            mostrar_rede()
        elif opcao == "2":
            consultar_modulo()
        elif opcao == "3":
            print("\nBFS:", " -> ".join(bfs(ORIGEM_ENERGIA)))
        elif opcao == "4":
            print("\nDFS:", " -> ".join(dfs(ORIGEM_ENERGIA)))
        elif opcao == "5":
            executar_rotas()
        elif opcao == "6":
            mostrar_criticos()
        elif opcao == "7":
            mostrar_matriz()
        elif opcao == "8":
            mostrar_modelos()
        elif opcao == "9":
            menu_simulacao()
        elif opcao == "10":
            alterar_status()
        elif opcao == "11":
            mostrar_eficiencia()
        elif opcao == "12":
            comparar_cenarios()
        elif opcao == "13":
            demonstrar_estruturas()
        elif opcao == "14":
            executar_testes()
        elif opcao == "0":
            print("SIGIC encerrado.")
            break
        else:
            print("Opção não reconhecida. Tente novamente.")


if __name__ == "__main__":
    try:
        menu()
    except (KeyboardInterrupt, EOFError):
        print("\nSIGIC encerrado pelo usuário.")
