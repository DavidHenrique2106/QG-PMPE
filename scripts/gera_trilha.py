"""Gera public/data/trilha.js a partir da aba "O que focar" da planilha de análise.

Ordem: todos os URGENTE (na ordem da planilha/PDF) e depois todos os MÉDIO.
Também monta o plano enxuto: distribui os blocos (de BLOCO_MIN minutos) que existem entre
INICIO e META (pela grade abaixo, igual à do app) entre os assuntos de cada matéria,
e calcula a data de início e a data-meta de cada assunto.

Uso: python3 scripts/gera_trilha.py
"""
import json
from datetime import date, timedelta
from pathlib import Path

import openpyxl

RAIZ = Path(__file__).resolve().parent.parent
INICIO = date(2026, 12, 17)  # primeiro dia do plano
META = date(2027, 2, 14)     # terminar a trilha uma semana antes da prova
PROVA = date(2027, 2, 21)
PESO_MEDIO = 0.5             # assunto MÉDIO recebe metade do tempo proporcional de um URGENTE

# Mesma grade de public/js/app.js (GRADE_PADRAO): uma matéria por dia, 3 blocos de 50 min
# (06h00-06h50 e 07h00-07h50 de teoria, +1 h de questões mais tarde). Só os blocos de matéria contam.
BLOCO_MIN = 50
GRADE = {
    0: ["port"] * 3,   # segunda: Português
    1: ["mat"] * 3,    # terça: Raciocínio Lógico
    2: ["const"] * 3,  # quarta: Direito Constitucional
    3: ["info"] * 3,   # quinta: Informática
    4: ["dh"] * 3,     # sexta: Direitos Humanos e Legislação
    5: ["hist"] * 3,   # sábado: História de PE
    6: [],             # domingo: redação + revisão
}
MAT = {"Língua Portuguesa": "port", "História de Pernambuco": "hist", "Raciocínio Lógico": "mat",
       "Informática": "info", "Direito Constitucional": "const",
       "Direitos Humanos e Legislação Extravagante": "dh"}

ws = openpyxl.load_workbook(RAIZ / "analise/Analise-PMPE-Soldado-2026.xlsx")["O que focar"]
itens = []
for prio, sigla in (("URGENTE", "U"), ("MÉDIO", "M")):
    for r in range(5, 40):
        if ws.cell(r, 1).value != prio:
            continue
        itens.append({
            "id": f"r{r}",  # linha da planilha: estável enquanto a planilha não for reordenada
            "p": sigla,
            "m": MAT[ws.cell(r, 2).value],
            "a": ws.cell(r, 3).value,
            "q": ws.cell(r, 4).value,
            "h": ws.cell(r, 7).value,
            "por": ws.cell(r, 5).value,
            "como": ws.cell(r, 6).value,
        })

# Datas de cada bloco disponível, por matéria
slots = {m: [] for m in MAT.values()}
d = INICIO
while d <= META:
    for m in GRADE[d.weekday()]:
        slots[m].append(d)
    d += timedelta(days=1)

def distribui(total, pesos, minimos):
    """Reparte `total` blocos inteiros proporcionalmente aos pesos, respeitando mínimos."""
    soma = sum(pesos)
    bruto = [total * p / soma for p in pesos]
    out = [max(mn, int(b)) for b, mn in zip(bruto, minimos)]
    resto = sorted(range(len(pesos)), key=lambda i: bruto[i] - int(bruto[i]), reverse=True)
    i = 0
    while sum(out) < total:
        out[resto[i % len(resto)]] += 1
        i += 1
    while sum(out) > total:  # tira de quem tem mais folga acima do mínimo
        j = max(range(len(out)), key=lambda k: out[k] - minimos[k])
        out[j] -= 1
    return out

for m, datas in slots.items():
    seq = [t for t in itens if t["m"] == m]  # já na ordem da trilha (URGENTE antes de MÉDIO)
    pesos = [t["h"] * (1 if t["p"] == "U" else PESO_MEDIO) for t in seq]
    mins = [2 if t["p"] == "U" else 1 for t in seq]
    blocos = distribui(len(datas), pesos, mins)
    pos = 0
    for t, b in zip(seq, blocos):
        t["b"] = b
        t["de"] = datas[pos].isoformat()
        t["ate"] = datas[pos + b - 1].isoformat()
        pos += b

plano = {"inicio": INICIO.isoformat(), "meta": META.isoformat(), "prova": PROVA.isoformat(),
         "blocoMin": BLOCO_MIN, "blocosSemana": {m: sum(x.count(m) for x in GRADE.values()) for m in MAT.values()}}
saida = RAIZ / "public/data/trilha.js"
saida.write_text(
    "/* Trilha de estudo: assuntos URGENTE e depois MÉDIO, na ordem do PDF de análise, com o plano enxuto\n"
    "   (b = blocos reservados, de blocoMin minutos; de/ate = período do assunto no plano).\n"
    "   Gerado por scripts/gera_trilha.py a partir de analise/Analise-PMPE-Soldado-2026.xlsx. */\n"
    "window.QG_PLANO=" + json.dumps(plano, ensure_ascii=False) + ";\n"
    "window.QG_TRILHA=" + json.dumps(itens, ensure_ascii=False, indent=0) + ";\n", encoding="utf-8")

print(f"{len(itens)} assuntos; plano de {INICIO:%d/%m} a {META:%d/%m}")
for m, datas in slots.items():
    seq = [t for t in itens if t["m"] == m]
    print(f"\n{m}: {len(datas)} blocos ({len(datas) * BLOCO_MIN / 60:.1f} h)")
    for t in seq:
        print(f"  {t['p']} {t['b']:>2} blocos  {t['de'][8:]}/{t['de'][5:7]} a {t['ate'][8:]}/{t['ate'][5:7]}  {t['a'][:60]}")
