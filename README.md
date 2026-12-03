# Algoritmo Genético para Posicionamento de Antenas (MATLAB)

Trabalho da AED (Atividades Externas da Disciplina) em que um **Algoritmo Genético (AG)** decide onde colocar até 5 antenas numa região quadrada para **cobrir a maior área possível usando o menor número de antenas**.

Cada antena tem sinal circular. O programa mostra a região, as antenas, as áreas cobertas e a evolução do fitness e da área por geração, e executa o AG 10 vezes para fazer a análise estatística.

---

## Ideia do algoritmo em 6 passos

1. **Indivíduo:** uma configuração de antenas, guardada como um vetor `[x1 y1 a1 ... x5 y5 a5]`. `x` e `y` são a posição (km) e `a` diz se a antena está ligada (1) ou desligada (0).
2. **População inicial:** 60 configurações sorteadas ao acaso.
3. **Avaliação (fitness):** `fitness = w1 · (área coberta / área total) − w2 · (antenas ligadas / máximo de antenas)`. Cobertura sobe a nota, antena a mais desconta.
4. **Seleção por torneio:** sorteia 3 indivíduos e o melhor vira "pai".
5. **Cruzamento e mutação:** os filhos misturam antenas de dois pais e depois sofrem pequenos ajustes de posição ou ligam/desligam antenas.
6. **Elitismo:** os 2 melhores passam direto para a próxima geração. Repete por 100 gerações.

A área coberta é calculada pelo **método da grade de pontos**: uma malha de 150 × 150 pontos cobre a região, e um ponto conta como coberto se estiver a no máximo `R` km de qualquer antena ligada. Isso já garante que só se conta a área dentro da região e que sobreposições não são contadas duas vezes.

---

## Requisitos

- MATLAB (qualquer versão recente, sem toolboxes) **ou** MATLAB Online (gratuito, até 20 h/mês).
- O programa é um único arquivo: `ag_antenas.m`.

## Como rodar

### Opção A: MATLAB instalado

1. Baixe o repositório (**Code → Download ZIP**) e extraia.
2. No MATLAB, deixe a pasta do projeto como **Current Folder**.
3. No Command Window, digite:

```matlab
ag_antenas
```

### Opção B: MATLAB Online (sem instalar nada)

1. Entre em [matlab.mathworks.com](https://matlab.mathworks.com) e escolha **Use now for free**.
2. Cole no Command Window:

```matlab
websave('ag_antenas.m','https://raw.githubusercontent.com/luisfilipe23122003-dot/AED-algoritmo-genetico-antenas/main/ag_antenas.m');
ag_antenas
```

---

## Como configurar

Todos os parâmetros ficam no bloco `PARAMETROS CONFIGURAVEIS`, no topo do `ag_antenas.m`. Depois de alterar, salve (Ctrl+S) e rode de novo.

| Parâmetro | Valor padrão | O que controla |
|---|---|---|
| `cfg.cenario` | `1` | Escolhe o cenário (1, 2 ou 3, veja abaixo) |
| `cfg.nMax` | `5` | Número máximo de antenas |
| `cfg.pop` | `60` | Tamanho da população |
| `cfg.ger` | `100` | Número de gerações |
| `cfg.pc` | `0.8` | Taxa de cruzamento |
| `cfg.pm` | `0.10` | Taxa de mutação (por antena) |
| `cfg.sigmaRel` | `0.10` | Tamanho da mutação nas posições (fração do lado da região) |
| `cfg.elite` | `2` | Quantos melhores passam direto (elitismo) |
| `cfg.torneio` | `3` | Tamanho do torneio |
| `cfg.w1` | `1.0` | Peso da cobertura no fitness |
| `cfg.w2` | `0.10` | Peso da penalidade por antena |
| `cfg.grid` | `150` | Resolução da grade (grid × grid pontos) |
| `cfg.nExec` | `10` | Número de execuções independentes |
| `cfg.estudo` | `false` | `true` roda o estudo de parâmetros (demora alguns minutos) |
| `cfg.figuras` | `true` | `false` desliga os gráficos (use junto com o estudo) |

> Para o estudo de parâmetros, use `cfg.estudo = true` e `cfg.figuras = false`. Para gerar as imagens, use `cfg.estudo = false` e `cfg.figuras = true`.

---

## Os cenários e por que cada um existe

| Cenário | Região | Raio da antena | Por que existe |
|---|---|---|---|
| **1** | 200 km² (lado ≈ 14,14 km) | 10 km | **Leitura literal do enunciado.** A distância do centro até o canto é exatamente 10 km, então uma antena no centro cobre tudo. Serve como **teste de validação**: sabemos a resposta certa (1 antena, 100%, fitness 0,98) e conferimos se o AG a encontra. |
| **2** | 200 km² (lado ≈ 14,14 km) | 4 km | **Problema realmente difícil, na mesma região.** Uma antena cobre só ~50 km² (25%). Quatro antenas somariam no máximo ~201 km² (só se não houvesse nenhuma sobreposição, o que é praticamente impossível com círculos num quadrado), então são necessárias as 5. Elas somam ~251 km², pouco mais que a região, então posição e sobreposição importam. É aqui que os parâmetros do AG fazem diferença. |
| **3** | 40.000 km² (lado = 200 km) | 10 km | **Outra interpretação possível do enunciado** ("200" como lado em km). 5 antenas cobrem no máximo ~3,9% da região, então o problema vira espalhar antenas sem sobreposição. Usa `w2 = 0.002` (com 0,1 a penalidade seria maior que o ganho de uma antena e o AG usaria só 1). |

---

## O que o programa gera

- **Command Window:** resultado de cada execução, estatísticas (média, desvio, mínimo e máximo) e a **melhor solução** (posições das antenas, quantidade, área coberta, % de cobertura e fitness).
- **Figuras** (também salvas em PNG):
  - `cenarioN_solucao.png`: a região, as antenas e as áreas cobertas.
  - `cenarioN_evolucao.png`: fitness e área coberta por geração (melhor indivíduo e média da população).
  - `cenarioN_convergencia.png`: a convergência das 10 execuções.
- **Log:** `log_cenarioN.txt` com toda a saída do Command Window.

> Cada execução apaga e recria o `log_cenarioN.txt` do cenário escolhido. Para guardar o log do estudo antes de rodar de novo, renomeie o arquivo.

---

## Resultados resumidos (10 execuções, sementes 1 a 10)

| Cenário | Antenas usadas | Área coberta (média ± desvio) | Melhor solução | Fitness (média) |
|---|---|---|---|---|
| 1 | 1 | 199,99 ± 0,01 km² | 200,00 km² (100%) | 0,9800 |
| 2 | 5 | 192,12 ± 0,25 km² | 192,56 km² (96,28%) | 0,8606 |

**Melhor solução do cenário 1:** 1 antena em (7,060; 7,051) km, 100% de cobertura, fitness 0,9800.

**Melhor solução do cenário 2** (execução 9): fitness 0,8628, 96,28% de cobertura.

| Antena | x (km) | y (km) |
|---|---|---|
| 1 | 3,900 | 7,023 |
| 2 | 3,636 | 11,765 |
| 3 | 3,532 | 2,076 |
| 4 | 10,890 | 10,623 |
| 5 | 10,714 | 3,436 |

A análise completa dos parâmetros (mutação, população, cruzamento e penalidade) está no relatório.

---

## Estrutura do repositório

```
AED-algoritmo-genetico-antenas/
├── ag_antenas.m        # programa completo (AG, gráficos, estatísticas, estudo)
├── README.md           # este arquivo
└── resultados/         # logs e imagens geradas pelos cenários
```

## Problemas comuns

- **A figura trava no MATLAB Online** ("Graphics timeout"): recarregue a aba (F5), deixe a aba aberta e em primeiro plano durante a execução e rode de novo. Se persistir, use `cfg.figuras = false` e olhe só os números.
- **O estudo demora:** ele faz 14 configurações × 10 execuções. Espere o `>>` voltar no Command Window.
- **Erro de arquivo não encontrado:** confira se a pasta com `ag_antenas.m` é a *Current Folder* do MATLAB.

## Autores

- Luís Filipe de moura
- Maydha
- Marco
- Felipe N

Disciplina: Inteligência Artificial · Professor(a): Victor
