"""Gera public/data/trilha.js a partir da aba "O que focar" da planilha de análise.

Ordem: todos os URGENTE (na ordem da planilha/PDF) e depois todos os MÉDIO.
Cada assunto é dividido em subtópicos (scripts/subtopicos.json); cada subtópico ocupa um bloco
de teoria (de BLOCO_MIN minutos) da grade abaixo, igual à do app, em sequência a partir de INICIO.
Daí saem a data de cada subtópico e o período (de/ate) de cada assunto.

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
# (06h00-06h50 e 07h00-07h50 de teoria, +1 h de questões mais tarde). Só os blocos de teoria
# recebem subtópico; o de questões cobre os subtópicos do dia.
BLOCO_MIN = 50
GRADE = {
    0: "port",   # segunda: Português
    1: "mat",    # terça: Raciocínio Lógico
    2: "const",  # quarta: Direito Constitucional
    3: "info",   # quinta: Informática
    4: "dh",     # sexta: Direitos Humanos e Legislação
    5: "hist",   # sábado: História de PE
    6: None,     # domingo: redação + revisão
}
TEORIA_POR_DIA = 2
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

SUB = json.loads((RAIZ / "scripts/subtopicos.json").read_text(encoding="utf-8"))
for t in itens:
    t["s"] = SUB.get(t["id"]) or [t["a"]]

# Datas de cada bloco de teoria disponível, por matéria
slots = {m: [] for m in MAT.values()}
d = INICIO
while d <= META:
    if GRADE[d.weekday()]:
        slots[GRADE[d.weekday()]] += [d] * TEORIA_POR_DIA
    d += timedelta(days=1)

for m, datas in slots.items():
    pos = 0
    for t in (t for t in itens if t["m"] == m):  # já na ordem da trilha (URGENTE antes de MÉDIO)
        n = len(t["s"])
        if pos + n > len(datas):
            raise SystemExit(f"{m}: subtópicos demais para os {len(datas)} blocos até {META:%d/%m}")
        t["b"] = n
        t["de"] = datas[pos].isoformat()
        t["ate"] = datas[pos + n - 1].isoformat()
        pos += n
    t_sobra = len(datas) - pos
    if t_sobra:
        print(f"{m}: sobram {t_sobra} blocos de teoria antes da meta (folga para revisar)")

plano = {"inicio": INICIO.isoformat(), "meta": META.isoformat(), "prova": PROVA.isoformat(),
         "blocoMin": BLOCO_MIN, "teoriaDia": TEORIA_POR_DIA}
saida = RAIZ / "public/data/trilha.js"
saida.write_text(
    "/* Trilha de estudo: assuntos URGENTE e depois MÉDIO, na ordem do PDF de análise, com o plano enxuto\n"
    "   (s = subtópicos, um por bloco de teoria de blocoMin minutos; b = nº de blocos; de/ate = período no plano).\n"
    "   Gerado por scripts/gera_trilha.py a partir de analise/Analise-PMPE-Soldado-2026.xlsx. */\n"
    "window.QG_PLANO=" + json.dumps(plano, ensure_ascii=False) + ";\n"
    "window.QG_TRILHA=" + json.dumps(itens, ensure_ascii=False, indent=0) + ";\n", encoding="utf-8")

print(f"{len(itens)} assuntos; plano de {INICIO:%d/%m} a {META:%d/%m}")
for m, datas in slots.items():
    seq = [t for t in itens if t["m"] == m]
    print(f"\n{m}: {len(datas)} blocos de teoria ({len(datas) * BLOCO_MIN / 60:.1f} h)")
    for t in seq:
        print(f"  {t['p']} {t['b']:>2} blocos  {t['de'][8:]}/{t['de'][5:7]} a {t['ate'][8:]}/{t['ate'][5:7]}  {t['a'][:60]}")
