# SIGIC — Aurora Siger

Sistema Inteligente de Gerenciamento da Infraestrutura da Colônia.

## Como executar
Requer Python 3.8 ou superior. Não requer bibliotecas externas (usa apenas `math` e `os`).

```bash
python codigo_fonte.py
```

Arquivo principal: `codigo_fonte.py`. O histórico de consumo usado pela regressão fica em
`arquivos_auxiliares/historico_consumo_simulado.csv` e é lido automaticamente ao iniciar.

## Arquivos da entrega
- `codigo_fonte.py` — sistema em Python (menu no terminal).
- `arquivos_auxiliares/historico_consumo_simulado.csv` — base histórica de consumo.
- `rede_colonia.pdf` — diagrama da rede (grafo com distâncias em metros).
- `documentacao_complementar.pdf` — documentação completa do projeto.
- `link_video.txt` — link do vídeo no YouTube (não listado).

## Funcionalidades (menu)
1. Visualizar a rede (lista de adjacência com distâncias em metros)
2. Consultar módulo (dados, conexões e distância até o armazenamento)
3. BFS — busca em largura
4. DFS — busca em profundidade
5. Dijkstra — menor rota a partir do Armazenamento de Energia + rota alternativa
6. Conexões e módulos críticos
7. Matriz de adjacência ponderada
8. Modelos matemáticos: regressão linear (consumo), perda na distribuição com otimização por derivada, regressão logística (risco)
9. Simulação energética: cenário padrão, tempestade de poeira ou personalizado, com plano de rede inteligente (smart grid)
10. Alterar status de um módulo (ativo, em manutenção, em alerta)
11. Indicadores de eficiência operacional
12. Comparação de cenários: cálculos lado a lado e a ação recomendada em cada um
13. Demonstração passo a passo das estruturas de dados (tupla, dicionário, lista, matriz, fila e pilha)
14. Testes automáticos com diferentes situações operacionais

## Exemplos de execução

Opção 5, destino Suporte Médico:
```
Menor rota de distribuição (Dijkstra):
Armazenamento de Energia -> Centro de Controle -> Suporte Médico
Distância total: 60 m
Rota alternativa sem repetir conexões: Armazenamento de Energia -> Habitação -> Suporte Médico (60 m)
```

Opção 10 (Produção de Oxigênio em manutenção) seguida da opção 6:
```
ANÁLISE DE PONTOS CRÍTICOS
CONEXÃO CRÍTICA: Armazenamento de Energia <-> Agricultura (30 m)
MÓDULO CRÍTICO: Armazenamento de Energia (sua falha separa a rede)
Componentes conexas entre os módulos em operação: 1
```

Opção 9, tempestade de poeira (trecho):
```
Saldo diário (geração - consumo): -457.36 kWh
Autonomia estimada da bateria: 1.97 dias
Probabilidade estimada de risco: 99.6%
CLASSIFICAÇÃO: ALERTA ENERGÉTICO.

Rede inteligente - cargas flexíveis que podem ser adiadas:
- Laboratório Científico: adiar 88.0 kWh/dia
- Agricultura: adiar 28.0 kWh/dia
Novo saldo após o ajuste: -341.36 kWh/dia
Nova autonomia: 2.64 dias (antes: 1.97 dias)
```

Opção 12 (tabela-resumo):
```
Cenário                                 Consumo  Geração    Saldo Autonomia   Risco
A - Operação padrão                         817      900       83         -      8%
B - Tempestade de poeira                    817      360     -457     2.0 d    100%
C - Tripulação cresce para 8                859      900       41         -     10%
D - Centro de Controle em manutenção        727      900      173         -     69%
E - Tempestade + oxigênio em alerta         817      360     -457     2.0 d    100%
```

Opção 14:
```
[OK] Rota padrão até o Suporte Médico tem 60 m
[OK] Habitação em manutenção: a rota desvia e mantém 60 m
...
9 de 9 testes aprovados.
```

Opção 11:
```
Distância média do armazenamento até os módulos: 41.4 m
Ligações redundantes (rotas de reserva): 5
Perda estimada na distribuição: 8.79 kWh/dia
Eficiência da distribuição: 98.92%
```

## Importante
Os dados são sintéticos e didáticos. Os resultados não representam medições reais nem podem comandar equipamentos.
