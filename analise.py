"""
IDEB das escolas públicas de Campinas/SP (INEP, 2005 a 2025): as escolas estão
batendo a meta e onde a melhora travou?

O que faz:
1. Abre as planilhas oficiais do INEP (zip com xlsx) da pasta dados/, confere
   cada uma e guarda num banco SQLite (dados/ideb.sqlite, recriado a cada
   execução) só o que interessa: as escolas de Campinas, o município de
   Campinas, o estado de São Paulo e o Brasil, em formato longo (uma linha por
   escola/local, etapa e ano).
2. Roda as consultas da pasta sql/ e salva cada resultado em resultados/.
3. Gera os gráficos em graficos/.
4. Escreve resultados/numeros.json, resultados/conclusoes.md e painel.html.

Como rodar:  python -I analise.py
"""
import html
import io
import json
import re
import sqlite3
import sys
import zipfile
from pathlib import Path
from string import Template

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import openpyxl
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

PASTA = Path(__file__).resolve().parent
DADOS = PASTA / "dados"
SQL = PASTA / "sql"
GRAFICOS = PASTA / "graficos"
RESULTADOS = PASTA / "resultados"
BANCO = DADOS / "ideb.sqlite"

CAMPINAS = 3509502  # código IBGE do município
ANOS = list(range(2005, 2026, 2))
ETAPAS = {"AI": "Anos iniciais (1º ao 5º ano)",
          "AF": "Anos finais (6º ao 9º ano)",
          "EM": "Ensino médio"}
# nome do arquivo publicado pelo INEP para cada etapa
ARQ_ETAPA = {"AI": "anos_iniciais", "AF": "anos_finais", "EM": "ensino_medio"}
# abas dos arquivos de Brasil e de UFs, na ordem AI, AF, EM
VAZIOS = {"-", "ND", "ND*", "--", ""}


# ---------- formatação no padrão brasileiro ----------

def br(valor, casas=1):
    if round(valor, casas) == 0:
        valor = 0.0  # evita "-0,00"
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def inteiro(valor):
    return br(int(valor), 0)


# ---------- 1. dados ----------

def abrir_planilha(nome_zip):
    """Abre o xlsx que vem dentro do zip publicado pelo INEP (sem extrair)."""
    caminho = DADOS / nome_zip
    if not caminho.exists():
        raise SystemExit(f"Não achei dados/{nome_zip}. Veja a parte 'Como rodar' do README.")
    arquivo = zipfile.ZipFile(caminho)
    xlsx = [n for n in arquivo.namelist() if n.lower().endswith(".xlsx")][0]
    # lido para a memória: o openpyxl precisa pular de um lado para o outro no arquivo
    return openpyxl.load_workbook(io.BytesIO(arquivo.read(xlsx)), read_only=True)


VIRGULAS = {"contagem": 0}  # números gravados como texto com vírgula ("261,98")


def numero(valor):
    """Converte a célula: '-', 'ND' e 'ND*' (sem dado ou não divulgado) viram vazio.
    Algumas células trazem o número como texto com vírgula decimal; esses viram número."""
    if valor is None or (isinstance(valor, str) and valor.strip() in VAZIOS):
        return None
    if isinstance(valor, str):
        VIRGULAS["contagem"] += 1
        return float(valor.strip().replace(".", "").replace(",", "."))
    return float(valor)


def cabecalho(linhas):
    """Nomes das colunas (linha 10 da planilha, códigos VL_...), conferidos contra
    os títulos da linha 7. Dois defeitos achados nas planilhas de 2025:
    - UFs, anos iniciais: VL_INDICADOR_REND_2023 aparece duas vezes; a segunda
      fica no bloco "Taxa de Aprovação - 2025";
    - Brasil, anos finais: a coluna "IDEB 2023" vem sem o código VL_OBSERVADO_2023.
    Nos dois casos o nome é corrigido pelo título e a correção é mostrada na tela."""
    titulos, codigos = linhas[6], linhas[9]
    nomes, vistos, corrigidos = [], set(), []
    bloco = ""
    for i, codigo in enumerate(codigos):
        titulo = str(titulos[i]) if i < len(titulos) and titulos[i] else ""
        if titulo:
            bloco = titulo
        nome = str(codigo).strip() if codigo else f"col{i}"
        ideb = re.match(r"IDEB\s+(\d{4})", titulo)
        if ideb and nome != f"VL_OBSERVADO_{ideb.group(1)}":
            novo = f"VL_OBSERVADO_{ideb.group(1)}"
            corrigidos.append(f"{nome} -> {novo}")
            nome = novo
        elif nome in vistos and re.search(r"_\d{4}$", nome):
            ano = re.search(r"(20\d\d)", bloco)
            if ano:
                novo = re.sub(r"\d{4}$", ano.group(1), nome)
                corrigidos.append(f"{nome} -> {novo}")
                nome = novo
        vistos.add(nome)
        nomes.append(nome)
    return nomes, corrigidos


def para_longo(registro, nivel, local, etapa, rede, id_escola=None, escola=None):
    """Uma linha por ano: rendimento (P), notas SAEB, nota padronizada (N), IDEB e meta."""
    saida = []
    for ano in ANOS:
        linha = {
            "nivel": nivel, "local": local, "etapa": etapa, "rede": rede,
            "id_escola": id_escola, "escola": escola, "ano": ano,
            "rendimento": numero(registro.get(f"VL_INDICADOR_REND_{ano}")),
            "nota_mat": numero(registro.get(f"VL_NOTA_MATEMATICA_{ano}")),
            "nota_por": numero(registro.get(f"VL_NOTA_PORTUGUES_{ano}")),
            "nota_padronizada": numero(registro.get(f"VL_NOTA_MEDIA_{ano}")),
            "ideb": numero(registro.get(f"VL_OBSERVADO_{ano}")),
            "meta": numero(registro.get(f"VL_PROJECAO_{ano}")),
        }
        if any(linha[c] is not None for c in ("rendimento", "nota_padronizada", "ideb", "meta")):
            saida.append(linha)
    return saida


def ler_aba(ws):
    """Devolve (nomes das colunas, correções, linhas de dados)."""
    linhas = []
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        linhas.append(row)
    nomes, corrigidos = cabecalho(linhas)
    return nomes, corrigidos, linhas[10:]


def carregar_banco():
    BANCO.unlink(missing_ok=True)
    con = sqlite3.connect(BANCO)
    registros = []
    print("Conferência dos dados (uma planilha por vez)")

    # escolas e município: só as linhas de Campinas
    for etapa, nome in ARQ_ETAPA.items():
        for tipo in ("escolas", "municipios"):
            wb = abrir_planilha(f"{nome}_{tipo}_2025.zip")
            ws = wb.worksheets[0]
            linhas_total = campinas = sem_dado = 0
            topo, nomes, corrigidos = [], None, []
            redes = {}
            for i, row in enumerate(ws.iter_rows(values_only=True)):
                if i <= 9:
                    topo.append(row)
                    if i == 9:
                        nomes, corrigidos = cabecalho(topo)
                    continue
                if i < 10 or not isinstance(row[1], (int, float)):
                    continue  # títulos e notas de rodapé
                linhas_total += 1
                if int(row[1]) != CAMPINAS:
                    continue
                campinas += 1
                reg = dict(zip(nomes, row))
                sem_dado += sum(1 for k, v in reg.items()
                                if k.startswith("VL_") and isinstance(v, str))
                rede = reg["REDE"]
                redes[rede] = redes.get(rede, 0) + 1
                if tipo == "escolas":
                    registros += para_longo(reg, "escola", "Campinas", etapa, rede,
                                            int(reg["ID_ESCOLA"]), str(reg["NO_ESCOLA"]).strip())
                else:
                    registros += para_longo(reg, "municipio", "Campinas", etapa, rede)
            wb.close()
            print(f"  {nome}_{tipo}: {inteiro(linhas_total)} linhas no Brasil, "
                  f"{campinas} de Campinas {redes}, {inteiro(sem_dado)} células sem dado ('-' ou 'ND')"
                  + (f"; cabeçalho corrigido: {', '.join(corrigidos)}" if corrigidos else ""))

    # Brasil e estado de São Paulo
    for arquivo, nivel, local in (("divulgacao_brasil_ideb_2025.zip", "brasil", "Brasil"),
                                  ("divulgacao_regioes_ufs_ideb_2025.zip", "uf", "São Paulo")):
        wb = abrir_planilha(arquivo)
        for ws, etapa in zip(wb.worksheets[:3], ARQ_ETAPA):
            nomes, corrigidos, dados = ler_aba(ws)
            achou = []
            for row in dados:
                if not row or row[0] is None:
                    continue
                if str(row[0]).strip() != local:
                    continue
                reg = dict(zip(nomes, row))
                rede = re.sub(r"\s*\(\d+\)$", "", str(row[1]).strip())  # tira a chamada de nota "(4)"
                achou.append(rede)
                registros += para_longo(reg, nivel, local, etapa, rede)
            aviso = f"; cabeçalho corrigido: {', '.join(corrigidos)}" if corrigidos else ""
            print(f"  {local}, aba '{ws.title}': redes {achou}{aviso}")
        wb.close()

    df = pd.DataFrame(registros)
    df.to_sql("ideb", con, index=False)

    # conferências na base montada
    cur = con.cursor()
    fora = cur.execute("""
        SELECT SUM(rendimento NOT BETWEEN 0 AND 1), SUM(nota_padronizada NOT BETWEEN 0 AND 10),
               SUM(ideb NOT BETWEEN 0 AND 10), SUM(meta NOT BETWEEN 0 AND 10)
        FROM ideb""").fetchone()
    # IDEB = N x P, arredondado a 1 casa; confere se o publicado bate com a conta
    diverge = cur.execute("""
        SELECT COUNT(*) FROM ideb
        WHERE ideb IS NOT NULL AND nota_padronizada IS NOT NULL AND rendimento IS NOT NULL
          AND ABS(ROUND(nota_padronizada * rendimento, 1) - ideb) > 0.051""").fetchone()[0]
    conferidos = cur.execute("""
        SELECT COUNT(*) FROM ideb
        WHERE ideb IS NOT NULL AND nota_padronizada IS NOT NULL AND rendimento IS NOT NULL""").fetchone()[0]
    repetidas = cur.execute("""
        SELECT COUNT(*) FROM (SELECT id_escola, etapa, ano, COUNT(*) n FROM ideb
                              WHERE nivel = 'escola' GROUP BY 1, 2, 3 HAVING n > 1)""").fetchone()[0]
    ideb_sem_partes = cur.execute("""
        SELECT COUNT(*) FROM ideb WHERE ideb IS NOT NULL
          AND (nota_padronizada IS NULL OR rendimento IS NULL)""").fetchone()[0]
    print(f"  Números gravados como texto com vírgula (convertidos): {VIRGULAS['contagem']}")
    print(f"  Valores fora da faixa (P, N, IDEB, meta): {fora}")
    print(f"  IDEB conferido contra N x P em {inteiro(conferidos)} linhas: {diverge} com diferença maior que 0,05")
    print(f"  IDEB publicado sem nota ou sem rendimento: {ideb_sem_partes}")
    print(f"  Escola repetida na mesma etapa e ano: {repetidas}")
    con.commit()
    return con




def rodar_consultas(con):
    RESULTADOS.mkdir(exist_ok=True)
    resultados = {}
    for arquivo in sorted(SQL.glob("*.sql")):
        df = pd.read_sql_query(arquivo.read_text(encoding="utf-8"), con)
        df.to_csv(RESULTADOS / f"{arquivo.stem}.csv", index=False, encoding="utf-8-sig")
        resultados[arquivo.stem] = df
        if arquivo.stem not in ("01_serie_historica", "07_escolas", "10_decomposicao_por_escola"):
            print(f"\n{arquivo.name}\n{df.to_string(index=False)}")
    return resultados


# ---------- 2. estatística ----------

SORTEIO = np.random.default_rng(2025)  # semente fixa: o resultado não muda entre execuções
REPETICOES = 5000


def correlacao(x, y):
    """Correlação de Pearson, com intervalo de 95% por reamostragem (bootstrap) e
    valor-p por permutação: quantas vezes uma correlação tão forte aparece se as
    duas colunas fossem embaralhadas ao acaso."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    r = np.corrcoef(x, y)[0, 1]
    n = len(x)
    idx = SORTEIO.integers(0, n, size=(REPETICOES, n))
    boot = [np.corrcoef(x[i], y[i])[0, 1] for i in idx]
    perm = [np.corrcoef(x, SORTEIO.permutation(y))[0, 1] for _ in range(REPETICOES)]
    p = (np.sum(np.abs(perm) >= abs(r)) + 1) / (REPETICOES + 1)
    return r, np.percentile(boot, 2.5), np.percentile(boot, 97.5), p


def diferenca_medias(a, b):
    """Diferença de médias (a - b), intervalo de 95% por bootstrap e valor-p por permutação."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    dif = a.mean() - b.mean()
    boot = [SORTEIO.choice(a, len(a)).mean() - SORTEIO.choice(b, len(b)).mean() for _ in range(REPETICOES)]
    juntos = np.concatenate([a, b])
    perm = []
    for _ in range(REPETICOES):
        m = SORTEIO.permutation(juntos)
        perm.append(m[:len(a)].mean() - m[len(a):].mean())
    p = (np.sum(np.abs(perm) >= abs(dif)) + 1) / (REPETICOES + 1)
    return dif, np.percentile(boot, 2.5), np.percentile(boot, 97.5), p


def estatistica(r):
    """Duas perguntas, por etapa, com as escolas públicas de Campinas:
    1. O que acompanha a diferença de IDEB entre escolas em 2025: a nota (N) ou
       a aprovação (P)? E as escolas que mais aprovam também aprendem mais?
    2. Quem mudou de 2019 para 2025: a variação do IDEB andou junto com a
       variação da nota ou da aprovação?
    3. Escolas estaduais e municipais têm IDEB médio diferente em 2025?"""
    esc = r["07_escolas"]
    linhas, redes = [], []
    for etapa in ETAPAS:
        e = esc[esc["etapa"] == etapa]
        a = e.dropna(subset=["ideb_2025", "n_2025", "p_2025"])
        m = e.dropna(subset=["ideb_2019", "ideb_2025", "n_2019", "n_2025", "p_2019", "p_2025"])
        d_ideb = m["ideb_2025"] - m["ideb_2019"]
        r_in = correlacao(a["ideb_2025"], a["n_2025"])
        r_ip = correlacao(a["ideb_2025"], a["p_2025"])
        r_pn = correlacao(a["p_2025"], a["n_2025"])
        r_dn = correlacao(d_ideb, m["n_2025"] - m["n_2019"])
        r_dp = correlacao(d_ideb, m["p_2025"] - m["p_2019"])
        linhas.append({
            "etapa": etapa, "escolas_2025": len(a),
            "pct_aprovacao_95_ou_mais": round(100 * (a["p_2025"] >= 0.95).mean(), 1),
            "r_ideb_nota": round(r_in[0], 2), "r2_ideb_nota_pct": round(100 * r_in[0] ** 2, 1),
            "r_ideb_aprovacao": round(r_ip[0], 2), "r2_ideb_aprovacao_pct": round(100 * r_ip[0] ** 2, 1),
            "r_aprovacao_nota": round(r_pn[0], 2), "ic95_aprovacao_nota": f"{r_pn[1]:.2f} a {r_pn[2]:.2f}",
            "p_aprovacao_nota": round(r_pn[3], 4),
            "escolas_2019_2025": len(m),
            "pct_cairam_2019_2025": round(100 * (d_ideb < 0).mean(), 1),
            "mediana_variacao_2019_2025": round(d_ideb.median(), 2),
            "r_variacao_ideb_nota": round(r_dn[0], 2), "ic95_variacao_nota": f"{r_dn[1]:.2f} a {r_dn[2]:.2f}",
            "p_variacao_nota": round(r_dn[3], 4),
            "r_variacao_ideb_aprovacao": round(r_dp[0], 2), "ic95_variacao_aprovacao": f"{r_dp[1]:.2f} a {r_dp[2]:.2f}",
            "p_variacao_aprovacao": round(r_dp[3], 4),
        })
        est = a.loc[a["rede"] == "Estadual", "ideb_2025"]
        mun = a.loc[a["rede"] == "Municipal", "ideb_2025"]
        if len(mun) >= 10 and len(est) >= 10:
            dif = diferenca_medias(est, mun)
            redes.append({
                "etapa": etapa, "escolas_estaduais": len(est), "escolas_municipais": len(mun),
                "media_estadual": round(est.mean(), 2), "media_municipal": round(mun.mean(), 2),
                "diferenca": round(dif[0], 2), "ic95": f"{dif[1]:.2f} a {dif[2]:.2f}",
                "p_permutacao": round(dif[3], 4),
            })
    est_df, redes_df = pd.DataFrame(linhas), pd.DataFrame(redes)
    est_df.to_csv(RESULTADOS / "08_estatistica.csv", index=False, encoding="utf-8-sig")
    redes_df.to_csv(RESULTADOS / "09_estadual_x_municipal.csv", index=False, encoding="utf-8-sig")
    print(f"\n08_estatistica (Python)\n{est_df.T.to_string()}")
    print(f"\n09_estadual_x_municipal (Python)\n{redes_df.to_string(index=False)}")
    r["08_estatistica"], r["09_estadual_x_municipal"] = est_df, redes_df


def media_pareada(x):
    """Média de uma variação medida na mesma escola (2025 menos 2019), com intervalo
    de 95% por bootstrap e valor-p por troca de sinal: se a variação média fosse zero,
    cada escola teria a mesma chance de ter subido ou caído o tanto que mudou."""
    x = np.asarray(x, float)
    media = x.mean()
    boot = SORTEIO.choice(x, size=(REPETICOES, len(x))).mean(axis=1)
    sinais = SORTEIO.choice([-1.0, 1.0], size=(REPETICOES, len(x)))
    nula = (sinais * x).mean(axis=1)
    p = (np.sum(np.abs(nula) >= abs(media)) + 1) / (REPETICOES + 1)
    return media, np.percentile(boot, 2.5), np.percentile(boot, 97.5), p


def nota_ou_aprovacao(r):
    """A pergunta principal: de 2019 a 2025, a escola pública média de Campinas
    perdeu IDEB pela nota ou pela aprovação? Usa a decomposição por escola da
    consulta 10 (cada escola comparada com ela mesma). Também compara a parte da
    nota entre escolas estaduais e municipais: como é variação dentro da escola,
    o que é fixo de cada escola (bairro, prédio) sai da conta."""
    dec = r["10_decomposicao_por_escola"]
    linhas, redes = [], []
    for etapa in ETAPAS:
        for rede in ("Todas", "Estadual", "Municipal"):
            d = dec[dec["etapa"] == etapa]
            if rede != "Todas":
                d = d[d["rede"] == rede]
            if len(d) < 10:
                continue
            nota = media_pareada(d["parte_nota"])
            apr = media_pareada(d["parte_aprovacao"])
            dif = media_pareada(d["parte_nota"] - d["parte_aprovacao"])
            linhas.append({
                "etapa": etapa, "rede": rede, "escolas": len(d),
                "media_variacao_ideb": round(d["variacao_ideb"].mean(), 3),
                "media_parte_nota": round(nota[0], 3), "ic95_parte_nota": f"{nota[1]:.3f} a {nota[2]:.3f}",
                "p_parte_nota": round(nota[3], 4),
                "media_parte_aprovacao": round(apr[0], 3), "ic95_parte_aprovacao": f"{apr[1]:.3f} a {apr[2]:.3f}",
                "p_parte_aprovacao": round(apr[3], 4),
                "nota_menos_aprovacao": round(dif[0], 3), "ic95_nota_menos_aprovacao": f"{dif[1]:.3f} a {dif[2]:.3f}",
                "p_nota_menos_aprovacao": round(dif[3], 4),
                "pct_escolas_nota_caiu": round(100 * (d["parte_nota"] < 0).mean(), 1),
                "escolas_nota_caiu": int((d["parte_nota"] < 0).sum()),
            })
        d = dec[dec["etapa"] == etapa]
        mun = d.loc[d["rede"] == "Municipal", "parte_nota"]
        est = d.loc[d["rede"] == "Estadual", "parte_nota"]
        if len(mun) >= 10 and len(est) >= 10:
            dif = diferenca_medias(mun, est)
            redes.append({
                "etapa": etapa, "escolas_municipais": len(mun), "escolas_estaduais": len(est),
                "parte_nota_municipal": round(mun.mean(), 3), "parte_nota_estadual": round(est.mean(), 3),
                "diferenca": round(dif[0], 3), "ic95": f"{dif[1]:.3f} a {dif[2]:.3f}",
                "p_permutacao": round(dif[3], 4),
            })
    df, redes_df = pd.DataFrame(linhas), pd.DataFrame(redes)
    df.to_csv(RESULTADOS / "11_nota_ou_aprovacao.csv", index=False, encoding="utf-8-sig")
    redes_df.to_csv(RESULTADOS / "12_trajetoria_por_rede.csv", index=False, encoding="utf-8-sig")
    print(f"\n11_nota_ou_aprovacao (Python)\n{df.to_string(index=False)}")
    print(f"\n12_trajetoria_por_rede (Python)\n{redes_df.to_string(index=False)}")
    r["11_nota_ou_aprovacao"], r["12_trajetoria_por_rede"] = df, redes_df


# ---------- 3. gráficos ----------

# paleta do projeto: verde de lousa para Campinas, caneta vermelha para queda e
# rede municipal, violeta para o estado, ocre para o Brasil e para a aprovação
LOUSA = "#1F6B52"
CANETA = "#C0392B"
VIOLETA = "#7A4FA3"
OCRE = "#B66A12"
APROVACAO = "#D69A2D"
TINTA = "#172A45"
GRAFITE = "#4B5870"
CINZA = "#98A29C"
FAIXA = "#F1ECE1"
LOCAIS = {"Campinas": (LOUSA, "-", 2.6), "Estado de SP": (VIOLETA, "--", 1.8),
          "Brasil": (OCRE, ":", 1.8)}
NOME_CURTO = {"AI": "Anos iniciais", "AF": "Anos finais", "EM": "Ensino médio"}
# etapas: tons de tinta + traço diferente + rótulo no fim da linha (as cores ficam para os locais)
ESTILO_ETAPA = {"AI": (TINTA, "-"), "AF": (GRAFITE, "--"), "EM": ("#7E8983", ":")}


def rotulos_finais(ax, itens, folga=0.16):
    """Escreve o valor final de cada linha sem um rótulo cobrir o outro:
    ordena pela altura e empurra para cima quem ficou perto demais."""
    itens = sorted(itens, key=lambda i: i[1])
    ultimo = None
    for x, y, texto, negrito in itens:
        y_txt = y if ultimo is None else max(y, ultimo + folga)
        ax.annotate(texto, (x, y), xytext=(x + 0.6, y_txt), textcoords="data", va="center",
                    fontsize=9.5, color=TINTA, fontweight="bold" if negrito else "normal")
        ultimo = y_txt

plt.rcParams.update({
    "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#B9BFB6", "axes.titlesize": 12.5, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.titlepad": 10, "text.color": TINTA,
    "axes.labelcolor": GRAFITE, "xtick.color": GRAFITE, "ytick.color": GRAFITE,
})


def salvar(fig, nome):
    fig.savefig(GRAFICOS / nome, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def comparavel(serie):
    """Rede usada na comparação entre locais: pública no fundamental, estadual no médio."""
    return serie[((serie["etapa"].isin(["AI", "AF"])) & (serie["rede"] == "Pública"))
                 | ((serie["etapa"] == "EM") & (serie["rede"] == "Estadual"))]


def grafico_serie(serie):
    df = comparavel(serie)
    fig, eixos = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)
    for ax, etapa in zip(eixos, ETAPAS):
        finais = []
        for local, (cor, estilo, largura) in LOCAIS.items():
            d = df[(df["etapa"] == etapa) & (df["local"] == local)].dropna(subset=["ideb"])
            ax.plot(d["ano"], d["ideb"], color=cor, linestyle=estilo, linewidth=largura,
                    marker="o", markersize=4 if local != "Campinas" else 5, label=local)
            ult = d.iloc[-1]
            finais.append((ult["ano"], ult["ideb"], f"{br(ult['ideb'])} {local.replace('Estado de ', '')}",
                           local == "Campinas"))
        rotulos_finais(ax, finais, folga=0.22)
        meta = df[(df["etapa"] == etapa) & (df["local"] == "Campinas")].dropna(subset=["meta"])
        ax.scatter(meta["ano"], meta["meta"], marker="_", s=160, color=TINTA, linewidths=2,
                   label="meta de Campinas", zorder=5)
        ax.axvspan(2020, 2022, color=FAIXA, zorder=0)
        ax.text(2021, 2.65, "pandemia", ha="center", fontsize=8.5, color=GRAFITE)
        ax.set_title(ETAPAS[etapa])
        ax.set_xticks([2005, 2009, 2013, 2017, 2021, 2025])
        ax.set_xlim(2004, 2030.5)
        ax.set_ylim(2.5, 7.3)
        ax.grid(axis="y", color="#E7E3D8")
        ax.set_axisbelow(True)
    eixos[0].set_ylabel("IDEB (0 a 10)")
    eixos[0].legend(loc="upper left", fontsize=9, frameon=False)
    fig.suptitle("Em 2023 e 2025, o IDEB de Campinas não passou do de 2019 em nenhuma etapa",
                 x=0.01, ha="left", fontsize=14, fontweight="bold", y=1.03)
    fig.tight_layout()
    salvar(fig, "serie_ideb.png")


def grafico_meta(meta_ed, meta_final):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 4.8), gridspec_kw={"width_ratios": [3, 2]})
    finais = []
    for etapa, (cor, estilo) in ESTILO_ETAPA.items():
        d = meta_ed[(meta_ed["etapa"] == etapa) & (meta_ed["rede"] == "Todas")]
        ax1.plot(d["ano"], d["pct_atingiu"], color=cor, linestyle=estilo, linewidth=2.2, marker="o",
                 markersize=5, label=NOME_CURTO[etapa])
        ult = d.iloc[-1]
        finais.append((ult["ano"], ult["pct_atingiu"], f"{br(ult['pct_atingiu'], 0)}% {NOME_CURTO[etapa].lower()}", False))
    rotulos_finais(ax1, finais, folga=6)
    ax1.set_xlim(2008, 2025.5)
    ax1.set_ylim(0, 100)
    ax1.set_xticks(range(2009, 2022, 2))
    ax1.set_ylabel("% das escolas com meta no ano")
    ax1.grid(axis="y", color="#E7E3D8")
    ax1.set_axisbelow(True)
    ax1.legend(frameon=False, fontsize=9.5, loc="lower left")
    ax1.set_title("Escolas públicas que bateram a própria meta, por edição")

    d = meta_final[meta_final["rede"].isin(["Estadual", "Municipal"])]
    rotulos = [f"{NOME_CURTO[e]} · {r}" for e, r in zip(d["etapa"], d["rede"])]
    ordem = {"AI": 0, "AF": 1, "EM": 2}
    d = d.assign(rotulo=rotulos, o=d["etapa"].map(ordem)).sort_values(["o", "rede"])
    y = range(len(d))
    ax2.barh(y, d["pct_chegou"], color=LOUSA, height=0.62)
    for yy, (v, n) in enumerate(zip(d["pct_chegou"], d["escolas"])):
        ax2.text(v + 1.5, yy, f"{br(v)}%  ({n} escolas)", va="center", fontsize=9.5)
    ax2.set_yticks(list(y))
    ax2.set_yticklabels(d["rotulo"])
    ax2.invert_yaxis()
    ax2.set_xlim(0, 100)
    ax2.xaxis.set_visible(False)
    ax2.spines["bottom"].set_visible(False)
    ax2.tick_params(axis="y", length=0)
    ax2.set_title("Em 2025, já estavam na meta final do ciclo (2021)?")
    fig.tight_layout()
    salvar(fig, "meta_escolas.png")


def grafico_decomposicao(dec):
    d = dec[dec["periodo"].str.endswith("2025")].copy()
    ordem_local = list(LOCAIS)
    fig, eixos = plt.subplots(1, 3, figsize=(15, 3.6), sharex=True)
    for ax, etapa in zip(eixos, ETAPAS):
        g = d[d["etapa"] == etapa].set_index("local").loc[ordem_local]
        y = range(len(g))
        for yy, (apr, flu, tot) in enumerate(zip(g["parte_aprendizado"], g["parte_fluxo"], g["variacao_ideb"])):
            # barras empilhadas a partir do zero: positivas para a direita, negativas para a esquerda
            pos, neg = 0, 0
            for valor, cor, nome in ((apr, LOUSA, "aprendizado (nota SAEB)"), (flu, APROVACAO, "fluxo (aprovação)")):
                inicio = pos if valor >= 0 else neg
                ax.barh(yy, valor, left=inicio, color=cor, height=0.58,
                        label=nome if (etapa == "AI" and yy == 0) else None, edgecolor="white", linewidth=1)
                if valor >= 0:
                    pos += valor
                else:
                    neg += valor
            ax.text(max(pos, 0) + 0.02, yy, f"{'+' if tot >= 0 else ''}{br(tot, 2)}", va="center", fontsize=9.5,
                    fontweight="bold")
        ax.axvline(0, color=TINTA, linewidth=1)
        ax.set_yticks(list(y))
        ax.set_yticklabels(g.index)
        ax.invert_yaxis()
        ax.tick_params(axis="y", length=0)
        ax.set_xlim(-0.35, 0.6)
        ax.grid(axis="x", color="#E7E3D8")
        ax.set_axisbelow(True)
        ax.set_title(ETAPAS[etapa])
    eixos[0].legend(frameon=False, fontsize=9, loc="lower right", bbox_to_anchor=(1.0, -0.42), ncol=2)
    fig.suptitle("De 2019 a 2025: de onde veio a variação do IDEB (pontos)", x=0.01, ha="left",
                 fontsize=14, fontweight="bold", y=1.04)
    fig.tight_layout()
    salvar(fig, "decomposicao_2019_2025.png")


def grafico_dispersao(esc):
    fig, eixos = plt.subplots(1, 3, figsize=(15, 4.4), sharey=True)
    for ax, etapa in zip(eixos, ETAPAS):
        d = esc[(esc["etapa"] == etapa)].dropna(subset=["n_2025", "p_2025"])
        for rede, cor in (("Estadual", LOUSA), ("Municipal", CANETA), ("Federal", OCRE)):
            g = d[d["rede"] == rede]
            if len(g):
                ax.scatter(g["p_2025"] * 100, g["n_2025"], s=26, color=cor, alpha=0.8, label=rede,
                           edgecolor="white", linewidth=0.6)
        ax.set_title(ETAPAS[etapa])
        ax.set_xlabel("Aprovação: indicador de rendimento (P), em %")
        ax.grid(color="#E7E3D8")
        ax.set_axisbelow(True)
    eixos[0].set_ylabel("Aprendizado: nota SAEB padronizada (N)")
    eixos[0].legend(frameon=False, fontsize=9)
    fig.suptitle("Escolas públicas de Campinas em 2025: a aprovação está perto de 100%, a nota varia muito",
                 x=0.01, ha="left", fontsize=14, fontweight="bold", y=1.03)
    fig.tight_layout()
    salvar(fig, "aprendizado_x_aprovacao.png")


def grafico_parte_nota(no):
    """Gráfico da pergunta principal: média, por escola, da parte da nota e da parte
    da aprovação na variação do IDEB de 2019 a 2025, com o intervalo de 95%."""
    d = no[no["rede"] != "Todas"].copy()
    d["o"] = d["etapa"].map({"AI": 0, "AF": 1, "EM": 2})
    d = d.sort_values(["o", "rede"]).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(10, 0.62 * len(d) + 1.6))
    for yy, linha in d.iterrows():
        cor = CANETA if linha["rede"] == "Municipal" else LOUSA
        for col, ic, desloc, marcador, c in (("media_parte_nota", "ic95_parte_nota", -0.12, "o", cor),
                                             ("media_parte_aprovacao", "ic95_parte_aprovacao", 0.16, "D", APROVACAO)):
            lo, hi = (float(v) for v in linha[ic].split(" a "))
            ax.plot([lo, hi], [yy + desloc] * 2, color=c, linewidth=2.4 if col.endswith("nota") else 1.6,
                    solid_capstyle="round")
            ax.scatter([linha[col]], [yy + desloc], color=c, marker=marcador,
                       s=58 if marcador == "o" else 34, zorder=3, edgecolor="white", linewidth=0.8)
        ax.text(0.66, yy - 0.12, f"{'+' if linha['media_parte_nota'] >= 0 else ''}{br(linha['media_parte_nota'], 2)}",
                va="center", fontsize=9.5, fontweight="bold", color=cor)
    ax.axvline(0, color=TINTA, linewidth=1)
    ax.set_yticks(range(len(d)))
    ax.set_yticklabels([f"{NOME_CURTO[e]} · {r.lower()} ({n} escolas)" for e, r, n in
                        zip(d["etapa"], d["rede"], d["escolas"])])
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(-0.65, 0.78)
    ax.set_xticks([-0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6])
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: br(v)))
    ax.set_xlabel("pontos de IDEB ganhos (+) ou perdidos (-) de 2019 a 2025, média por escola")
    ax.grid(axis="x", color="#E7E3D8")
    ax.set_axisbelow(True)
    ax.scatter([], [], color=GRAFITE, marker="o", label="parte da nota do SAEB")
    ax.scatter([], [], color=APROVACAO, marker="D", label="parte da aprovação")
    ax.legend(frameon=False, fontsize=9, loc="upper left", bbox_to_anchor=(0, -0.13), ncol=2)
    ax.set_title("Cada escola comparada com ela mesma: as municipais perderam IDEB pela nota\n"
                 "(linha = intervalo de 95% por bootstrap)", fontsize=12.5)
    fig.tight_layout()
    salvar(fig, "parte_da_nota_por_rede.png")


def grafico_variacao(var):
    fig, ax = plt.subplots(figsize=(10, 4.2))
    for etapa, (cor, estilo) in ESTILO_ETAPA.items():
        d = var[var["etapa"] == etapa]
        ax.plot(d["ano"], d["pct_cairam"], color=cor, linestyle=estilo, linewidth=2.2, marker="o",
                markersize=5, label=NOME_CURTO[etapa])
    ax.set_ylim(0, 100)
    ax.set_xticks(range(2009, 2026, 2))
    ax.set_ylabel("% das escolas que caíram")
    ax.grid(axis="y", color="#E7E3D8")
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=9.5)
    ax.set_title("Escolas públicas que tiveram IDEB menor que na edição anterior")
    fig.tight_layout()
    salvar(fig, "escolas_que_cairam.png")


# ---------- 4. números e conclusões ----------

def calcular_numeros(r):
    vg = r["00_visao_geral"].set_index("etapa")
    meta_final = r["03_meta_final_em_2025"]
    dec = r["04_decomposicao"]
    var = r["05_variacao_por_edicao"]
    top = r["06_escolas_que_mais_melhoraram"]
    est = r["08_estatistica"].set_index("etapa")
    redes = r["09_estadual_x_municipal"].set_index("etapa")
    serie = comparavel(r["01_serie_historica"])
    mf = meta_final.set_index(["etapa", "rede"])

    def dec_campinas(etapa, periodo):
        return dec[(dec["etapa"] == etapa) & (dec["local"] == "Campinas") & (dec["periodo"] == periodo)].iloc[0]

    def nota(etapa, local, ano, coluna):
        return serie[(serie["etapa"] == etapa) & (serie["local"] == local) & (serie["ano"] == ano)][coluna].iloc[0]

    t = {"ano_final": 2025, "ano_inicial": 2005}
    for e in ETAPAS:
        v = vg.loc[e]
        t[f"{e}_escolas"] = inteiro(v["escolas_com_ideb_2025"])
        t[f"{e}_campinas"] = br(v["campinas_2025"])
        t[f"{e}_sp"] = br(v["sp_2025"])
        t[f"{e}_brasil"] = br(v["brasil_2025"])
        t[f"{e}_2019"] = br(v["campinas_2019"])
        t[f"{e}_meta2021"] = br(v["campinas_meta_2021"])
        t[f"{e}_melhor"] = br(v["campinas_melhor"])
        t[f"{e}_ano_melhor"] = str(int(v["campinas_ano_melhor"]))
        t[f"{e}_var1925"] = br(v["variacao_2019_2025"])
        t[f"{e}_dist_meta"] = br(v["distancia_meta_2021"])
        t[f"{e}_edicoes_meta"] = str(int(v["edicoes_com_meta"]))
        t[f"{e}_edicoes_batida"] = str(int(v["edicoes_meta_batida"]))
        t[f"{e}_ultima_batida"] = "" if pd.isna(v["ultima_meta_batida"]) else str(int(v["ultima_meta_batida"]))
        for rede in ("Todas", "Estadual", "Municipal"):
            if (e, rede) in mf.index:
                t[f"{e}_{rede.lower()}_pct_meta"] = br(mf.loc[(e, rede), "pct_chegou"])
                t[f"{e}_{rede.lower()}_n_meta"] = inteiro(mf.loc[(e, rede), "escolas"])
                t[f"{e}_{rede.lower()}_chegaram"] = inteiro(mf.loc[(e, rede), "chegaram_a_meta_2021"])
        d = dec_campinas(e, "2019-2025")
        t[f"{e}_dec_apr"] = br(d["parte_aprendizado"], 2)
        t[f"{e}_dec_flu"] = br(d["parte_fluxo"], 2)
        t[f"{e}_n2019"] = br(d["n_inicio"], 2)
        t[f"{e}_n2025"] = br(d["n_fim"], 2)
        t[f"{e}_p2019"] = br(100 * d["p_inicio"])
        t[f"{e}_p2025"] = br(100 * d["p_fim"])
        for materia, col in (("mat", "nota_mat"), ("por", "nota_por")):
            t[f"{e}_{materia}_2019"] = br(nota(e, "Campinas", 2019, col))
            t[f"{e}_{materia}_2025"] = br(nota(e, "Campinas", 2025, col))
            t[f"{e}_{materia}_var"] = br(nota(e, "Campinas", 2025, col) - nota(e, "Campinas", 2019, col))
        s = est.loc[e]
        t[f"{e}_pct_aprov95"] = br(s["pct_aprovacao_95_ou_mais"])
        t[f"{e}_r2_nota"] = br(s["r2_ideb_nota_pct"], 0)
        t[f"{e}_r2_aprov"] = br(s["r2_ideb_aprovacao_pct"], 0)
        t[f"{e}_r_aprov_nota"] = br(s["r_aprovacao_nota"], 2)
        t[f"{e}_r_var_nota"] = br(s["r_variacao_ideb_nota"], 2)
        t[f"{e}_r_var_aprov"] = br(s["r_variacao_ideb_aprovacao"], 2)
        t[f"{e}_pct_cairam_1925"] = br(s["pct_cairam_2019_2025"])
        t[f"{e}_n_1925"] = inteiro(s["escolas_2019_2025"])
        t[f"{e}_top_escola"] = top[top["etapa"] == e].iloc[0]["escola"].title()
        t[f"{e}_top_var"] = br(top[top["etapa"] == e].iloc[0]["variacao"])
        t[f"{e}_top_de"] = br(top[top["etapa"] == e].iloc[0]["ideb_2019"])
        t[f"{e}_top_para"] = br(top[top["etapa"] == e].iloc[0]["ideb_2025"])
        if e in redes.index:
            rr = redes.loc[e]
            t[f"{e}_media_est"] = br(rr["media_estadual"])
            t[f"{e}_media_mun"] = br(rr["media_municipal"])
            t[f"{e}_dif_redes"] = br(rr["diferenca"])
            ic = [float(x) for x in rr["ic95"].split(" a ")]
            t[f"{e}_dif_ic"] = f"{br(ic[0])} a {br(ic[1])}"
            t[f"{e}_dif_p"] = "menor que 0,001" if rr["p_permutacao"] < 0.001 else br(rr["p_permutacao"], 3)
    # Campinas x SP no começo e no fim da série (anos iniciais)
    t["AI_campinas_2005"] = br(nota("AI", "Campinas", 2005, "ideb"))
    t["AI_sp_2005"] = br(nota("AI", "Estado de SP", 2005, "ideb"))
    # pior edição para as escolas: maior % que caiu
    pior = var.loc[var["pct_cairam"].idxmax()]
    t["pior_edicao_etapa"] = NOME_CURTO[pior["etapa"]].lower()
    t["pior_edicao_ano"] = str(int(pior["ano"]))
    t["pior_edicao_pct"] = br(pior["pct_cairam"])
    t["escolas_total"] = inteiro(r["07_escolas"]["id_escola"].nunique())
    me = r["02_meta_por_edicao"]
    for ano in (2015, 2021):
        t[f"AI_todas_{ano}_pct"] = br(me[(me["etapa"] == "AI") & (me["rede"] == "Todas") & (me["ano"] == ano)]["pct_atingiu"].iloc[0])
    # a própria rede pública de Campinas: a planilha da cidade tem a linha "Pública" nas três
    # etapas (só a do estado não tem no ensino médio, por isso a comparação entre locais usa a estadual)
    pub = r["01_serie_historica"]
    pub = pub[(pub["local"] == "Campinas") & (pub["rede"] == "Pública")].dropna(subset=["ideb"])

    def ideb_pub(etapa, ano):
        return pub[(pub["etapa"] == etapa) & (pub["ano"] == ano)]["ideb"].iloc[0]

    def nas(etapas):
        return " e ".join(("no " if e == "EM" else "nos ") + NOME_CURTO[e].lower() for e in etapas)

    abaixo, igual, acima, passou = [], [], [], []
    for e in ETAPAS:
        t[f"{e}_pub_2019"] = br(ideb_pub(e, 2019))
        t[f"{e}_pub_2025"] = br(ideb_pub(e, 2025))
        dif = round(ideb_pub(e, 2025) - ideb_pub(e, 2019), 1)
        (abaixo if dif < 0 else igual if dif == 0 else acima).append(e)
        if max(ideb_pub(e, 2023), ideb_pub(e, 2025)) > ideb_pub(e, 2019):
            passou.append(e)
    t["etapas_abaixo_2019"] = str(len(abaixo))
    partes = ([f"ficou abaixo do de 2019 {nas(abaixo)}"] if abaixo else []) \
        + ([f"igual {nas(igual)}"] if igual else []) + ([f"acima {nas(acima)}"] if acima else [])
    t["pub_2019_2025"] = ", e ".join(partes)
    t["pub_depois_2019"] = ("em 2023 e 2025, nenhuma etapa passou do IDEB de 2019" if not passou
                            else f"em 2023 ou 2025, o IDEB passou do de 2019 {nas(passou)}")
    pico = [e for e in ETAPAS if pub.loc[pub["etapa"] == e].sort_values("ano")
            .loc[lambda d: d["ideb"] == d["ideb"].max(), "ano"].iloc[0] == 2021]
    t["pico_2021"] = nas(pico)
    t["AF_dec_apr_abs"] = br(abs(dec_campinas("AF", "2019-2025")["parte_aprendizado"]), 2)
    # frases que dependem do sinal dos números: escritas a partir deles, não fixas
    n_caiu = [e for e in ETAPAS if dec_campinas(e, "2019-2025")["n_fim"] < dec_campinas(e, "2019-2025")["n_inicio"]]
    t["nota_caiu_em"] = ("nas três etapas" if len(n_caiu) == 3
                         else "em " + " e ".join(NOME_CURTO[e].lower() for e in n_caiu))
    br_dec = dec[(dec["local"] == "Brasil") & (dec["periodo"] == "2019-2025")]
    puxado = [NOME_CURTO[x.etapa].lower() for x in br_dec.itertuples() if x.parte_fluxo > 2 * x.parte_aprendizado]
    t["brasil_puxado_fluxo"] = " e ".join(puxado)
    sp05 = nota("AI", "Estado de SP", 2005, "ideb")
    ca05 = nota("AI", "Campinas", 2005, "ideb")
    ca25, sp25 = vg.loc["AI", "campinas_2025"], vg.loc["AI", "sp_2025"]
    t["AI_virada"] = (f"a cidade começou na frente e hoje está um pouco abaixo ({t['AI_campinas']} contra {t['AI_sp']})"
                      if ca05 > sp05 and ca25 < sp25
                      else "a diferença mudou de " + br(ca05 - sp05) + " para " + br(ca25 - sp25) + " ponto")

    # pergunta principal: parte da nota e da aprovação, média por escola (consulta 10 + bootstrap)
    no = r["11_nota_ou_aprovacao"].set_index(["etapa", "rede"])
    tr = r["12_trajetoria_por_rede"].set_index("etapa")

    def ic(texto, casas=2, perda=False):
        lo, hi = (float(v) for v in texto.split(" a "))
        if perda:  # escrito como perda: "-0,50 a -0,20" vira "0,20 a 0,50"
            lo, hi = -hi, -lo
        return f"{br(lo, casas)} a {br(hi, casas)}"

    def p_txt(p):
        return "menor que 0,001" if p < 0.001 else br(p, 3)

    for (e, rede), linha in no.iterrows():
        k = f"{e}_{rede.lower()}"
        t[f"{k}_escolas_pares"] = inteiro(linha["escolas"])
        t[f"{k}_pnota"] = br(linha["media_parte_nota"], 2)
        t[f"{k}_pnota_ic"] = ic(linha["ic95_parte_nota"])
        t[f"{k}_pnota_p"] = p_txt(linha["p_parte_nota"])
        t[f"{k}_papr"] = br(linha["media_parte_aprovacao"], 2)
        t[f"{k}_papr_ic"] = ic(linha["ic95_parte_aprovacao"])
        t[f"{k}_nota_caiu_n"] = inteiro(linha["escolas_nota_caiu"])
        t[f"{k}_nota_caiu_pct"] = br(linha["pct_escolas_nota_caiu"])
        if float(linha["ic95_parte_nota"].split(" a ")[1]) < 0:  # perda só quando o intervalo todo é negativo
            t[f"{k}_perda_nota"] = br(-linha["media_parte_nota"], 2)
            t[f"{k}_perda_nota_ic"] = ic(linha["ic95_parte_nota"], perda=True)
    t["papr_min"] = br(no["media_parte_aprovacao"].min(), 2)
    t["papr_max"] = br(no["media_parte_aprovacao"].max(), 2)
    for e, linha in tr.iterrows():
        t[f"{e}_traj_dif"] = br(abs(linha["diferenca"]), 2)
        t[f"{e}_traj_dif_ic"] = ic(linha["ic95"], perda=linha["diferenca"] < 0)
        t[f"{e}_traj_p"] = p_txt(linha["p_permutacao"])

    conclusoes = [
        f"Pergunta principal: de 2019 a 2025, cada escola pública comparada com ela mesma, a escola "
        f"municipal de anos iniciais perdeu em média {t['AI_municipal_perda_nota']} ponto de IDEB pela nota do "
        f"SAEB (intervalo de 95%: {t['AI_municipal_perda_nota_ic']}; {t['AI_municipal_escolas_pares']} escolas), "
        f"e a de anos finais {t['AF_municipal_perda_nota']} ({t['AF_municipal_perda_nota_ic']}; "
        f"{t['AF_municipal_escolas_pares']} escolas). A estadual de anos iniciais ficou em "
        f"{t['AI_estadual_pnota']} ({t['AI_estadual_pnota_ic']}). A parte da aprovação foi pequena em todos "
        f"os grupos (entre {t['papr_min']} e {t['papr_max']} ponto).",
        f"Meta: a rede pública de Campinas só bateu a meta do IDEB em {t['AI_edicoes_batida']} de "
        f"{t['AI_edicoes_meta']} edições nos anos iniciais (a última em {t['AI_ultima_batida']}) e em "
        f"{t['AF_edicoes_batida']} de {t['AF_edicoes_meta']} nos anos finais (a última em {t['AF_ultima_batida']}). "
        f"No ensino médio, que só tem meta em 2019 e 2021, bateu em {t['EM_edicoes_batida']} de {t['EM_edicoes_meta']}.",
        f"Melhora travada: em 2025 o IDEB da rede pública de Campinas {t['pub_2019_2025']}: "
        f"{t['AI_pub_2025']} contra {t['AI_pub_2019']} nos anos iniciais, {t['AF_pub_2025']} contra "
        f"{t['AF_pub_2019']} nos anos finais e {t['EM_pub_2025']} contra {t['EM_pub_2019']} no ensino médio. "
        f"Na comparação com o estado e o Brasil (no ensino médio, rede estadual, porque a planilha do estado "
        f"não tem a linha pública), Campinas teve {t['AI_campinas']}, {t['AF_campinas']} e {t['EM_campinas']}, "
        f"o estado de SP {t['AI_sp']}, {t['AF_sp']} e {t['EM_sp']}, e o Brasil {t['AI_brasil']}, "
        f"{t['AF_brasil']} e {t['EM_brasil']}. "
        f"Em 2005, Campinas tinha {t['AI_campinas_2005']} nos anos iniciais e o estado {t['AI_sp_2005']}: "
        f"{t['AI_virada']}.",
        f"Escolas na meta: o INEP não fixou metas para 2023 e 2025. Usando a meta final do ciclo (a de 2021) "
        f"como régua, só {t['AF_todas_pct_meta']}% das {t['AF_todas_n_meta']} escolas públicas de anos finais "
        f"tinham chegado a ela em 2025. Nos anos iniciais foram {t['AI_todas_pct_meta']}%: "
        f"{t['AI_estadual_pct_meta']}% das estaduais e {t['AI_municipal_pct_meta']}% das municipais. "
        f"No ensino médio, {t['EM_todas_pct_meta']}%.",
        f"Onde travou: de 2019 a 2025 a nota SAEB padronizada (aprendizado) de Campinas caiu {t['nota_caiu_em']} "
        f"e tirou {t['AF_dec_apr_abs']} ponto do IDEB dos anos finais; a aprovação (fluxo) quase não "
        f"mudou ({t['AF_p2019']}% para {t['AF_p2025']}%). No 9º ano, a média de matemática foi de "
        f"{t['AF_mat_2019']} para {t['AF_mat_2025']} na escala SAEB, e a de português de {t['AF_por_2019']} "
        f"para {t['AF_por_2025']}. O Brasil subiu no mesmo período, puxado pela aprovação "
        f"({t['brasil_puxado_fluxo']}).",
        f"Estatística: entre as escolas, a aprovação já está perto do teto ({t['AI_pct_aprov95']}% das escolas "
        f"de anos iniciais e {t['AF_pct_aprov95']}% das de anos finais aprovam 95% ou mais). Sozinha, a nota "
        f"acompanha {t['AF_r2_nota']}% da diferença de IDEB entre escolas de anos finais, e a aprovação "
        f"{t['AF_r2_aprov']}%. De 2019 a 2025, a correlação entre a variação do IDEB e a variação da nota foi "
        f"{t['AF_r_var_nota']} nos anos finais, contra {t['AF_r_var_aprov']} com a variação da aprovação.",
        f"Redes: nos anos iniciais, as escolas estaduais tiveram IDEB médio {t['AI_media_est']} em 2025 e as "
        f"municipais {t['AI_media_mun']}, diferença de {t['AI_dif_redes']} ponto (intervalo de 95%: "
        f"{t['AI_dif_ic']}; valor-p por permutação {t['AI_dif_p']}). Nos anos finais a diferença foi de "
        f"{t['AF_dif_redes']} ponto. A maior subida de 2019 a 2025 nos anos iniciais foi da escola "
        f"{t['AI_top_escola']} ({t['AI_top_de']} para {t['AI_top_para']}).",
        f"Recomendação: concentrar o esforço no aprendizado dos anos finais (6º ao 9º ano), em especial "
        f"matemática, e nas escolas municipais de anos iniciais. As escolas municipais são onde a distância até "
        f"a meta é maior, mas isso não prova que a causa seja a rede: as duas redes atendem bairros diferentes, "
        f"e estes dados não trazem o nível socioeconômico das escolas. A aprovação já não tem espaço para puxar "
        f"o IDEB: o ganho daqui para a frente precisa vir da nota.",
    ]
    # os 3 números principais, já formatados, para o README e o post
    destaques = [
        {"numero": t["AI_municipal_pnota"],
         "texto": f"ponto de IDEB perdido pela nota, em média, por escola municipal de anos iniciais de 2019 a 2025 "
                  f"(intervalo de 95%: {t['AI_municipal_pnota_ic']})"},
        {"numero": f"{t['AF_todas_pct_meta']}%",
         "texto": "das escolas públicas de anos finais já chegaram à meta de 2021"},
        {"numero": f"{t['AI_municipal_pct_meta']}%",
         "texto": f"das escolas municipais de anos iniciais na meta (estaduais: {t['AI_estadual_pct_meta']}%)"},
        {"numero": f"{t['etapas_abaixo_2019']} de 3",
         "texto": "etapas da rede pública com IDEB 2025 abaixo do de 2019"},
    ]
    return t, conclusoes, destaques


# ---------- 5. painel ----------

def registros(df):
    """DataFrame -> lista de dicts com NaN virando null no JSON."""
    return json.loads(df.to_json(orient="records", force_ascii=False))


def gerar_painel(t, conclusoes, r):
    escolas = r["07_escolas"].copy()
    escolas["escola"] = escolas["escola"].str.title()
    dados = {
        "etapas": NOME_CURTO,
        "serie": registros(r["01_serie_historica"]),
        "metaEdicao": registros(r["02_meta_por_edicao"]),
        "metaFinal": registros(r["03_meta_final_em_2025"]),
        "decomposicao": registros(r["04_decomposicao"]),
        "variacao": registros(r["05_variacao_por_edicao"]),
        "escolas": registros(escolas.drop(columns=["id_escola"])),
        "estatistica": registros(r["08_estatistica"]),
        "notaAprovacao": registros(r["11_nota_ou_aprovacao"]),
        "trajetoria": registros(r["12_trajetoria_por_rede"]),
    }
    valores = {chave: html.escape(str(valor)) for chave, valor in t.items()}
    for n, c in enumerate(conclusoes, start=1):
        valores[f"achado{n}"] = html.escape(c)
    # "</" escapado para o JSON não fechar a tag <script> por engano
    valores["dados_json"] = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
    modelo = Template((PASTA / "painel_modelo.html").read_text(encoding="utf-8"))
    (PASTA / "painel.html").write_text(modelo.substitute(valores), encoding="utf-8")


def main():
    GRAFICOS.mkdir(exist_ok=True)
    # --reaproveitar: usa o banco já montado (só para testar o resto mais rápido)
    if "--reaproveitar" in sys.argv and BANCO.exists():
        con = sqlite3.connect(BANCO)
    else:
        con = carregar_banco()
    r = rodar_consultas(con)
    con.close()
    estatistica(r)
    nota_ou_aprovacao(r)

    grafico_serie(r["01_serie_historica"])
    grafico_meta(r["02_meta_por_edicao"], r["03_meta_final_em_2025"])
    grafico_decomposicao(r["04_decomposicao"])
    grafico_dispersao(r["07_escolas"])
    grafico_variacao(r["05_variacao_por_edicao"])
    grafico_parte_nota(r["11_nota_ou_aprovacao"])

    t, conclusoes, destaques = calcular_numeros(r)
    (RESULTADOS / "numeros.json").write_text(
        json.dumps({"texto": t, "destaques": destaques, "conclusoes": conclusoes}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    (RESULTADOS / "conclusoes.md").write_text(
        "\n".join(f"{i}. {c}" for i, c in enumerate(conclusoes, start=1)) + "\n", encoding="utf-8")
    if (PASTA / "painel_modelo.html").exists():
        gerar_painel(t, conclusoes, r)

    print("\nConclusões")
    for i, c in enumerate(conclusoes, start=1):
        print(f"  {i}. {c}")
    print("\nPronto: graficos/, resultados/ e painel.html atualizados.")


if __name__ == "__main__":
    main()
