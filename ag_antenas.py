import argparse
from dataclasses import dataclass, replace
from math import sqrt
from pathlib import Path
from statistics import stdev

import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.figure import Figure
from matplotlib.patches import Circle, Rectangle


# ===================== PARÂMETROS CONFIGURÁVEIS =====================
@dataclass(frozen=True)
class Configuracao:
    cenario: int = 1           # 1 = raio 10 km, 2 = raio 4 km, 3 = lado 200 km
    n_max: int = 5             # Número máximo de antenas por solução
    pop: int = 60              # Tamanho da população
    ger: int = 100             # Gerações por execução
    pc: float = 0.8            # Probabilidade de cruzamento por par de pais
    pm: float = 0.10           # Probabilidade de cada mutação por antena
    sigma_rel: float = 0.10    # Desvio gaussiano como fração do lado
    elite: int = 2             # Melhores indivíduos preservados por geração
    torneio: int = 3           # Candidatos sorteados por torneio
    w1: float = 1.0            # Peso da cobertura
    w2: float = 0.10           # Peso da penalidade pelo uso de antenas
    grade: int = 150           # Número de células em cada eixo
    n_exec: int = 10           # Número de execuções com sementes distintas
    estudo: bool = False       # Inclui o estudo de parâmetros após as rodadas
    lado: float = sqrt(200)    # Lado da região (km)
    raio: float = 10           # Raio de cobertura (km)

    @property
    def area_regiao(self):
        return self.lado ** 2

    @property
    def sigma(self):
        return self.sigma_rel * self.lado


@dataclass
class Execucao:
    individuo: np.ndarray
    melhor_fitness: np.ndarray
    melhor_area: np.ndarray
    fitness_medio: np.ndarray

    @property
    def fitness(self):
        return self.melhor_fitness[-1]

    @property
    def area(self):
        return self.melhor_area[-1]

    @property
    def n_ativas(self):
        return np.count_nonzero(self.individuo[:, 2])


# ===================== COBERTURA E FITNESS =====================
def antenas_ativas(individuo):
    """Filtra os blocos cuja terceira coluna indica que a antena está ligada."""
    return individuo[individuo[:, 2] == 1]


def mascara_cobertura(individuo, cfg, centros):
    """Marca os centros de célula que estão no raio de alguma antena ativa."""
    coberta = np.zeros((cfg.grade, cfg.grade), dtype=bool)
    for x, y, _ in antenas_ativas(individuo):
        # Colunas da matriz são x e linhas são y. O OU evita dupla contagem.
        dx2 = (centros - x) ** 2
        dy2 = (centros - y) ** 2
        coberta |= dx2[None, :] + dy2[:, None] <= cfg.raio ** 2
    return coberta


def avaliar(populacao, cfg, centros):
    """Calcula a área estimada e o fitness de cada indivíduo."""
    fracoes = np.empty(len(populacao))
    for i, individuo in enumerate(populacao):
        coberta = mascara_cobertura(individuo, cfg, centros)
        fracoes[i] = np.count_nonzero(coberta) / coberta.size

    n_ativas = np.count_nonzero(populacao[:, :, 2], axis=1)
    fitness = cfg.w1 * fracoes - cfg.w2 * (n_ativas / cfg.n_max)
    return fitness, fracoes * cfg.area_regiao


# ===================== NÚCLEO DO ALGORITMO GENÉTICO =====================
def iniciar_populacao(cfg, rng):
    """Sorteia posições no quadrado e estados ligados ou desligados."""
    populacao = rng.random((cfg.pop, cfg.n_max, 3))
    populacao[:, :, :2] *= cfg.lado
    populacao[:, :, 2] = populacao[:, :, 2] > 0.5
    return populacao


def selecionar_torneio(populacao, fitness, cfg, rng):
    """Sorteia candidatos com reposição e retorna o de maior fitness."""
    candidatos = rng.integers(len(populacao), size=cfg.torneio)
    return populacao[candidatos[np.argmax(fitness[candidatos])]]


def cruzar(pai1, pai2, cfg, rng):
    """Troca blocos entre os pais com um corte entre duas antenas."""
    corte = rng.integers(1, cfg.n_max)
    filho1 = np.concatenate((pai1[:corte], pai2[corte:]))
    filho2 = np.concatenate((pai2[:corte], pai1[corte:]))
    return filho1, filho2


def mutar(individuo, cfg, rng):
    """Aplica dois sorteios independentes por antena: posição e liga/desliga."""
    filho = individuo.copy()
    for antena in filho:
        if rng.random() < cfg.pm:
            posicao = antena[:2] + rng.normal(0, cfg.sigma, size=2)
            antena[:2] = np.clip(posicao, 0, cfg.lado)
        if rng.random() < cfg.pm:
            antena[2] = 1 - antena[2]
    return filho


def rodar_ag(cfg, centros, semente):
    """Evolui a população e retorna a solução final e o histórico das gerações."""
    rng = np.random.default_rng(semente)
    populacao = iniciar_populacao(cfg, rng)
    melhor_fitness = np.empty(cfg.ger)
    melhor_area = np.empty(cfg.ger)
    fitness_medio = np.empty(cfg.ger)

    for geracao in range(cfg.ger):
        fitness, areas = avaliar(populacao, cfg, centros)
        ordem = np.argsort(-fitness, kind="stable")
        melhor = ordem[0]
        melhor_fitness[geracao] = fitness[melhor]
        melhor_area[geracao] = areas[melhor]
        fitness_medio[geracao] = fitness.mean()
        if geracao == cfg.ger - 1:
            break

        # Preserva a elite antes de completar a população com os descendentes.
        populacao, fitness = populacao[ordem], fitness[ordem]
        nova_populacao = list(populacao[:cfg.elite])
        while len(nova_populacao) < cfg.pop:
            pai1 = selecionar_torneio(populacao, fitness, cfg, rng)
            pai2 = selecionar_torneio(populacao, fitness, cfg, rng)
            filhos = (pai1, pai2)
            if cfg.n_max > 1 and rng.random() < cfg.pc:
                filhos = cruzar(pai1, pai2, cfg, rng)
            nova_populacao.extend(mutar(filho, cfg, rng) for filho in filhos)
        populacao = np.asarray(nova_populacao[:cfg.pop])

    return Execucao(populacao[melhor], melhor_fitness, melhor_area, fitness_medio)


# ===================== ESTATÍSTICAS E MELHOR SOLUÇÃO =====================
def resumo_execucoes(execucoes):
    """Separa fitness, área e número de antenas para agregar os resultados."""
    return (
        [r.fitness for r in execucoes],
        [r.area for r in execucoes],
        [r.n_ativas for r in execucoes],
    )


def desvio_amostral(valores):
    """Usa o mesmo desvio amostral do MATLAB, com zero para uma execução."""
    return stdev(map(float, valores)) if len(valores) > 1 else 0.0


def relatar_resultados(execucoes, cfg, registrar):
    """Imprime o resumo e retorna a melhor execução, escolhida por fitness."""
    fitness, areas, antenas = resumo_execucoes(execucoes)
    registrar(f"\n=== ESTATÍSTICAS ({len(execucoes)} execuções) ===")
    registrar(f"Fitness : média {np.mean(fitness):.4f} | desvio {desvio_amostral(fitness):.4f}"
              f" | min {min(fitness):.4f} | max {max(fitness):.4f}")
    registrar(f"Área    : média {np.mean(areas):.3f} | desvio {desvio_amostral(areas):.3f}"
              f" | min {min(areas):.3f} | max {max(areas):.3f} km²")
    registrar(f"Antenas : média {np.mean(antenas):.2f} | min {min(antenas)} | max {max(antenas)}")

    indice = int(np.argmax(fitness))
    melhor = execucoes[indice]
    registrar(f"\n=== MELHOR SOLUÇÃO (execução {indice + 1}) ===")
    for i, (x, y, _) in enumerate(antenas_ativas(melhor.individuo), start=1):
        registrar(f"Antena {i}: x = {x:.3f} km | y = {y:.3f} km")
    registrar(f"Antenas usadas : {melhor.n_ativas}")
    registrar(f"Área coberta   : {melhor.area:.3f} km²")
    registrar(f"Cobertura      : {100 * melhor.area / cfg.area_regiao:.2f}%")
    registrar(f"Fitness        : {melhor.fitness:.4f}")
    return melhor


# ===================== GRÁFICOS =====================
def gerar_graficos(melhor, execucoes, cfg, centros, pasta):
    """Salva mapa de cobertura, evolução e convergência em arquivos PNG."""
    prefixo = f"cenario{cfg.cenario}"
    figura = Figure(figsize=(7, 6), layout="constrained")
    eixo = figura.subplots()
    coberta = mascara_cobertura(melhor.individuo, cfg, centros)
    eixo.imshow(coberta, origin="lower", extent=(0, cfg.lado, 0, cfg.lado),
                cmap=ListedColormap(["#ffd9d9", "#99e699"]),
                vmin=0, vmax=1, interpolation="nearest")
    eixo.add_patch(Rectangle((0, 0), cfg.lado, cfg.lado, fill=False, edgecolor="black"))
    for i, (x, y, _) in enumerate(antenas_ativas(melhor.individuo), start=1):
        eixo.add_patch(Circle((x, y), cfg.raio, fill=False, edgecolor="blue"))
        eixo.plot(x, y, "r^")
        eixo.annotate(f"A{i}", (x, y), xytext=(5, 4), textcoords="offset points")
    margem = 0.05 * cfg.lado
    eixo.set(xlim=(-margem, cfg.lado + margem), ylim=(-margem, cfg.lado + margem),
             xlabel="x (km)", ylabel="y (km)",
             title=f"Cenário {cfg.cenario}: {melhor.n_ativas} antena(s), {coberta.mean():.2%} de cobertura")
    figura.savefig(pasta / f"{prefixo}_solucao.png", dpi=150)

    geracoes = range(1, cfg.ger + 1)
    figura = Figure(figsize=(10, 4), layout="constrained")
    fitness, area = figura.subplots(1, 2)
    fitness.plot(geracoes, melhor.melhor_fitness, label="Melhor")
    fitness.plot(geracoes, melhor.fitness_medio, "r--", label="Média da população")
    fitness.set(xlabel="Geração", ylabel="Fitness", title="Evolução do fitness")
    fitness.legend()
    fitness.grid()
    area.plot(geracoes, melhor.melhor_area, color="green")
    area.set(xlabel="Geração", ylabel="Área coberta (km²)", title="Evolução da área coberta")
    area.grid()
    figura.savefig(pasta / f"{prefixo}_evolucao.png", dpi=150)

    figura = Figure(figsize=(8, 4), layout="constrained")
    eixo = figura.subplots()
    for execucao in execucoes:
        eixo.plot(geracoes, execucao.melhor_fitness)
    eixo.set(xlabel="Geração", ylabel="Melhor fitness",
             title=f"Convergência das {len(execucoes)} execuções")
    eixo.grid()
    figura.savefig(pasta / f"{prefixo}_convergencia.png", dpi=150)


# ===================== ESTUDO DE PARÂMETROS =====================
def estudar_parametros(cfg, centros, registrar):
    """Varia um parâmetro por vez e reutiliza as sementes das rodadas principais."""
    penalidades = [0, 0.001, 0.002, 0.01] if cfg.cenario == 3 else [0, 0.05, 0.10, 0.30]
    variacoes = {
        "pm": [0.01, 0.05, 0.10, 0.30],
        "pop": [20, 60, 100],
        "pc": [0.5, 0.8, 1.0],
        "w2": penalidades,
    }
    for campo, valores in variacoes.items():
        registrar(f"\n--- Estudo: variando {campo} ({cfg.n_exec} execuções por valor) ---")
        for valor in valores:
            variante = replace(cfg, **{campo: valor})
            execucoes = [rodar_ag(variante, centros, s) for s in range(1, cfg.n_exec + 1)]
            fitness, areas, antenas = resumo_execucoes(execucoes)
            registrar(f"{campo} = {valor:<5g} | fitness {np.mean(fitness):.4f} ± {desvio_amostral(fitness):.4f}"
                      f" | área {np.mean(areas):.2f} ± {desvio_amostral(areas):.2f} km²"
                      f" | antenas {np.mean(antenas):.2f}")


# ===================== EXECUÇÃO PRINCIPAL =====================
def main():
    """Escolhe o cenário, executa as rodadas e gera os artefatos."""
    cfg = Configuracao()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cenario", type=int, choices=(1, 2, 3), default=cfg.cenario)
    parser.add_argument("--estudo", action="store_true", default=cfg.estudo)
    args = parser.parse_args()

    cfg = replace(cfg, cenario=args.cenario, estudo=args.estudo)
    if cfg.cenario == 2:
        cfg = replace(cfg, raio=4)
    elif cfg.cenario == 3:
        cfg = replace(cfg, lado=200, w2=0.002, sigma_rel=0.05)

    # Amostra no centro de cada célula, sempre dentro do quadrado.
    centros = (np.arange(cfg.grade) + 0.5) * cfg.lado / cfg.grade
    pasta = Path("resultados")
    pasta.mkdir(exist_ok=True)
    # Mantém o log do estudo separado do log padrão.
    sufixo_log = "_estudo" if cfg.estudo else ""
    caminho_log = pasta / f"log_cenario{cfg.cenario}{sufixo_log}.txt"
    with caminho_log.open("w", encoding="utf-8") as log:
        def registrar(mensagem):
            print(mensagem, flush=True)
            print(mensagem, file=log, flush=True)

        registrar(f"CENÁRIO {cfg.cenario}: lado = {cfg.lado:.2f} km | área = {cfg.area_regiao:.1f} km²"
                  f" | raio = {cfg.raio:g} km | w2 = {cfg.w2:g}\n")
        execucoes = []
        for semente in range(1, cfg.n_exec + 1):
            resultado = rodar_ag(cfg, centros, semente)
            execucoes.append(resultado)
            registrar(f"Exec {semente:2d} | fitness = {resultado.fitness:.4f}"
                      f" | área = {resultado.area:.3f} km² | antenas = {resultado.n_ativas}")

        melhor = relatar_resultados(execucoes, cfg, registrar)
        gerar_graficos(melhor, execucoes, cfg, centros, pasta)
        if cfg.estudo:
            estudar_parametros(cfg, centros, registrar)

    print(f"\nLog salvo em {caminho_log}. Gráficos salvos em {pasta}/.")


if __name__ == "__main__":
    main()