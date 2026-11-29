function ag_antenas()
% ALGORITMO GENETICO PARA POSICIONAMENTO DE ANTENAS
% Como rodar: abra a pasta no VSCode/MATLAB e digite  ag_antenas  no Command Window.

clear; clc; close all;

%% ===================== PARAMETROS CONFIGURAVEIS =====================
% CENARIO (troque so este numero):
%   1 = Enunciado literal: regiao de 200 km^2 (lado ~14,14 km), raio 10 km
%   2 = Regiao de 200 km^2, raio 4 km (problema dificil: exige varias antenas)
%   3 = Quadrado de 200 km de LADO (40.000 km^2), raio 10 km (5 antenas cobrem ~4%)
cfg.cenario    = 1;
cfg.nMax       = 5;                 % maximo de antenas
cfg.pop        = 60;                % tamanho da populacao
cfg.ger        = 100;               % numero de geracoes
cfg.pc         = 0.8;               % taxa de cruzamento
cfg.pm         = 0.10;              % taxa de mutacao (por antena)
cfg.sigmaRel   = 0.10;              % desvio da mutacao gaussiana (fracao do lado L)
cfg.elite      = 2;                 % qtd de elitismo
cfg.torneio    = 3;                 % tamanho do torneio
cfg.w1         = 1.0;               % peso da cobertura no fitness
cfg.w2         = 0.10;              % peso da penalidade por antena
cfg.grid       = 150;               % resolucao da grade (grid x grid pontos)
cfg.nExec      = 10;                % numero de execucoes independentes
cfg.estudo     = false;             % true = roda estudo de parametros no final

% Configuracao do cenario escolhido
switch cfg.cenario
    case 1
        cfg.L = sqrt(200); cfg.R = 10;
    case 2
        cfg.L = sqrt(200); cfg.R = 4;
    case 3
        cfg.L = 200;       cfg.R = 10;
        cfg.w2 = 0.002;    % penalidade menor: cada antena cobre so ~0,8% da regiao
        cfg.sigmaRel = 0.05;
    otherwise
        error('cfg.cenario deve ser 1, 2 ou 3');
end
cfg.areaRegiao = cfg.L^2;           % area total da regiao (km^2)
cfg.sigma = cfg.sigmaRel * cfg.L;   % desvio da mutacao em km

% Salva toda a saida do Command Window em um arquivo de log (para o relatorio)
arqLog = sprintf('log_cenario%d.txt', cfg.cenario);
diary off; if isfile(arqLog), delete(arqLog); end
diary(arqLog);
fprintf('CENARIO %d: lado = %.2f km | area = %.1f km2 | raio = %g km | w2 = %g\n\n', ...
    cfg.cenario, cfg.L, cfg.areaRegiao, cfg.R, cfg.w2);

% Grade de pontos (centros das celulas) usada para calcular a area coberta
gx = ((1:cfg.grid) - 0.5) * cfg.L / cfg.grid;
[cfg.GX, cfg.GY] = meshgrid(gx, gx);
cfg.gx = gx;

%% ===================== EXECUCOES =====================
res = struct('ind', {}, 'fit', {}, 'area', {}, 'hist', {});
for e = 1:cfg.nExec
    rng(e);                          % semente diferente por execucao (reprodutivel)
    [melhor, hist] = rodarAG(cfg);
    res(e).ind = melhor.ind; res(e).fit = melhor.fit;
    res(e).area = melhor.area; res(e).hist = hist;
    fprintf('Exec %2d | fitness = %.4f | area = %.3f km2 | antenas = %d\n', ...
        e, melhor.fit, melhor.area, sum(melhor.ind(3:3:end) > 0.5));
end

%% ===================== ESTATISTICAS =====================
fits  = [res.fit]; areas = [res.area];
nAnt  = arrayfun(@(r) sum(r.ind(3:3:end) > 0.5), res);
fprintf('\n=== ESTATISTICAS (%d execucoes) ===\n', cfg.nExec);
fprintf('Fitness : media %.4f | desvio %.4f | min %.4f | max %.4f\n', mean(fits), std(fits), min(fits), max(fits));
fprintf('Area    : media %.3f | desvio %.3f | min %.3f | max %.3f km2\n', mean(areas), std(areas), min(areas), max(areas));
fprintf('Antenas : media %.2f | min %d | max %d\n', mean(nAnt), min(nAnt), max(nAnt));

%% ===================== MELHOR SOLUCAO =====================
[~, ib] = max(fits);
b = res(ib);
A = reshape(b.ind, 3, [])';
A = A(A(:,3) > 0.5, :);
fprintf('\n=== MELHOR SOLUCAO (execucao %d) ===\n', ib);
for i = 1:size(A,1)
    fprintf('Antena %d: x = %.3f km | y = %.3f km\n', i, A(i,1), A(i,2));
end
fprintf('Antenas usadas : %d\n', size(A,1));
fprintf('Area coberta   : %.3f km2\n', b.area);
fprintf('Cobertura      : %.2f %%\n', 100 * b.area / cfg.areaRegiao);
fprintf('Fitness        : %.4f\n', b.fit);

%% ===================== GRAFICOS =====================
plotarSolucao(b.ind, cfg);
saveas(gcf, sprintf('cenario%d_solucao.png', cfg.cenario));

figure('Name', 'Evolucao (melhor execucao)', 'Color', 'w');
subplot(1,2,1);
plot(b.hist.fit, 'b-', 'LineWidth', 2); hold on;
plot(b.hist.media, 'r--', 'LineWidth', 1);
xlabel('Geracao'); ylabel('Fitness'); legend('Melhor', 'Media da populacao', 'Location', 'southeast');
title('Evolucao do fitness'); grid on;
subplot(1,2,2);
plot(b.hist.area, 'g-', 'LineWidth', 2);
xlabel('Geracao'); ylabel('Area coberta (km^2)'); title('Evolucao da area coberta'); grid on;

saveas(gcf, sprintf('cenario%d_evolucao.png', cfg.cenario));

figure('Name', 'Todas as execucoes', 'Color', 'w');
hold on;
for e = 1:cfg.nExec, plot(res(e).hist.fit, 'LineWidth', 1); end
xlabel('Geracao'); ylabel('Melhor fitness'); title('Convergencia das 10 execucoes'); grid on;
saveas(gcf, sprintf('cenario%d_convergencia.png', cfg.cenario));

%% ===================== ESTUDO DE PARAMETROS (opcional) =====================
if cfg.estudo
    estudoParametros(cfg, 'pm',  [0.01 0.05 0.10 0.30]);
    estudoParametros(cfg, 'pop', [20 60 100]);
    estudoParametros(cfg, 'pc',  [0.5 0.8 1.0]);
    if cfg.cenario == 3
        estudoParametros(cfg, 'w2', [0 0.001 0.002 0.01]);
    else
        estudoParametros(cfg, 'w2', [0 0.05 0.10 0.30]);
    end
end
diary off;
fprintf('\nLog salvo em %s\n', arqLog);
end

%% ===================== NUCLEO DO AG =====================
function [melhor, hist] = rodarAG(cfg)
    P = iniciarPop(cfg);
    hist.fit = zeros(cfg.ger,1); hist.area = zeros(cfg.ger,1); hist.media = zeros(cfg.ger,1);
    for g = 1:cfg.ger
        [fit, ar] = avaliar(P, cfg);
        [fit, idx] = sort(fit, 'descend');
        P = P(idx,:); ar = ar(idx);
        hist.fit(g) = fit(1); hist.area(g) = ar(1); hist.media(g) = mean(fit);
        if g == cfg.ger, break; end

        novos = P(1:cfg.elite, :);                 % ELITISMO
        while size(novos,1) < cfg.pop
            p1 = torneio(P, fit, cfg);             % SELECAO
            p2 = torneio(P, fit, cfg);
            if rand < cfg.pc                       % CRUZAMENTO
                [f1, f2] = cruzar(p1, p2, cfg);
            else
                f1 = p1; f2 = p2;
            end
            novos = [novos; mutar(f1, cfg); mutar(f2, cfg)]; %#ok<AGROW> MUTACAO
        end
        P = novos(1:cfg.pop, :);
    end
    melhor.ind = P(1,:); melhor.fit = hist.fit(end); melhor.area = hist.area(end);
end

function P = iniciarPop(cfg)
    % Individuo: [x1 y1 a1 x2 y2 a2 ... ], a = 1 (antena ativa) ou 0 (desligada)
    P = zeros(cfg.pop, 3*cfg.nMax);
    for j = 1:cfg.nMax
        b = 3*(j-1);
        P(:, b+1) = rand(cfg.pop,1) * cfg.L;
        P(:, b+2) = rand(cfg.pop,1) * cfg.L;
        P(:, b+3) = double(rand(cfg.pop,1) > 0.5);
    end
end

function [fit, ar] = avaliar(P, cfg)
    n = size(P,1);
    fit = zeros(n,1); ar = zeros(n,1);
    for i = 1:n
        ar(i)  = areaCoberta(P(i,:), cfg);
        nAtivas = sum(P(i, 3:3:end) > 0.5);
        % FITNESS = recompensa pela cobertura - penalidade pelo numero de antenas
        fit(i) = cfg.w1 * (ar(i) / cfg.areaRegiao) - cfg.w2 * (nAtivas / cfg.nMax);
    end
end

function a = areaCoberta(ind, cfg)
    % Metodo da grade: ponto coberto se estiver a <= R de QUALQUER antena ativa.
    % Isso desconta sobreposicoes e considera so a area dentro da regiao.
    A = reshape(ind, 3, [])';
    A = A(A(:,3) > 0.5, :);
    if isempty(A), a = 0; return; end
    cob = false(size(cfg.GX));
    for i = 1:size(A,1)
        cob = cob | ((cfg.GX - A(i,1)).^2 + (cfg.GY - A(i,2)).^2 <= cfg.R^2);
    end
    a = nnz(cob) / numel(cob) * cfg.L^2;
end

function ind = torneio(P, fit, cfg)
    idx = randi(size(P,1), cfg.torneio, 1);
    [~, k] = max(fit(idx));
    ind = P(idx(k), :);
end

function [f1, f2] = cruzar(p1, p2, cfg)
    % Cruzamento de 1 ponto, cortando entre antenas (cada antena e um bloco)
    corte = 3 * randi(cfg.nMax - 1);
    f1 = [p1(1:corte) p2(corte+1:end)];
    f2 = [p2(1:corte) p1(corte+1:end)];
end

function ind = mutar(ind, cfg)
    for j = 1:cfg.nMax
        b = 3*(j-1);
        if rand < cfg.pm   % perturbacao gaussiana na posicao (mantem dentro da regiao)
            ind(b+1:b+2) = min(max(ind(b+1:b+2) + cfg.sigma * randn(1,2), 0), cfg.L);
        end
        if rand < cfg.pm   % liga/desliga a antena
            ind(b+3) = 1 - ind(b+3);
        end
    end
end

%% ===================== GRAFICO DA SOLUCAO =====================
function plotarSolucao(ind, cfg)
    A = reshape(ind, 3, [])';
    A = A(A(:,3) > 0.5, :);
    cob = false(size(cfg.GX));
    for i = 1:size(A,1)
        cob = cob | ((cfg.GX - A(i,1)).^2 + (cfg.GY - A(i,2)).^2 <= cfg.R^2);
    end
    figure('Name', 'Melhor solucao', 'Color', 'w');
    imagesc(cfg.gx, cfg.gx, double(cob)); set(gca, 'YDir', 'normal'); hold on;
    colormap([1 0.85 0.85; 0.6 0.9 0.6]);   % vermelho claro = descoberto, verde = coberto
    caxis([0 1]);
    rectangle('Position', [0 0 cfg.L cfg.L], 'EdgeColor', 'k', 'LineWidth', 2);
    t = linspace(0, 2*pi, 200);
    for i = 1:size(A,1)
        plot(A(i,1) + cfg.R*cos(t), A(i,2) + cfg.R*sin(t), 'b-', 'LineWidth', 1.5);
        plot(A(i,1), A(i,2), 'r^', 'MarkerFaceColor', 'r', 'MarkerSize', 9);
        text(A(i,1), A(i,2), sprintf('  A%d', i), 'FontWeight', 'bold');
    end
    axis equal; xlim([-1 cfg.L+1]); ylim([-1 cfg.L+1]);
    xlabel('x (km)'); ylabel('y (km)');
    pct = 100 * nnz(cob) / numel(cob);
    title(sprintf('Melhor solucao: %d antena(s), cobertura %.2f%%', size(A,1), pct));
end

%% ===================== ESTUDO DE PARAMETROS =====================
function estudoParametros(cfg, campo, valores)
    fprintf('\n--- Estudo: variando "%s" (%d execucoes cada) ---\n', campo, cfg.nExec);
    for v = valores
        c = cfg; c.(campo) = v;
        f = zeros(1, c.nExec); a = zeros(1, c.nExec); n = zeros(1, c.nExec);
        for e = 1:c.nExec
            rng(e);
            m = rodarAG(c);
            f(e) = m.fit; a(e) = m.area; n(e) = sum(m.ind(3:3:end) > 0.5);
        end
        fprintf('%s = %-5g | fitness %.4f +- %.4f | area %.2f +- %.2f km2 | antenas %.2f\n', ...
            campo, v, mean(f), std(f), mean(a), std(a), mean(n));
    end
end
