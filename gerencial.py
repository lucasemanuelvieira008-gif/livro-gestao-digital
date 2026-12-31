import calendar
from decimal import Decimal
from . import repo, financeiro, calculos, integracao
n, total, Z = calculos.n, calculos.total, Decimal(0)
LEITE = "Pecuária leiteira"

# Catálogo-base exibido na página 12. Fórmulas só são publicadas quando
# existem dados de origem suficientes; os demais ficam explicitamente indisponíveis.
CATALOGO = [
    ("Produção leiteira", "Produção total", "L", "maior", "leite.dia", "Soma da produção da manhã e da tarde"),
    ("Produção leiteira", "Média diária", "L/dia", "maior", "leite.dia", "Produção total ÷ dias com registro"),
    ("Produção leiteira", "Média por vaca", "L/vaca/dia", "maior", "leite.dia", "Litros produzidos ÷ soma das vacas em lactação por dia"),
    ("Produção leiteira", "Preço médio", "R$/L", "maior", "leite.dia", "Receita do leite ÷ litros faturados"),
    ("Produção leiteira", "Custo por litro", "R$/L", "menor", "caixa.saidas", "Despesas atribuídas à pecuária leiteira ÷ litros produzidos"),
    ("Produção leiteira", "Margem por litro", "R$/L", "maior", "leite.dia + caixa.saidas", "Preço médio − custo por litro"),
    ("Produção leiteira", "Litros vendidos", "L", "maior", "leite.dia", "Soma dos litros vendidos"),
    ("Agricultura", "Área plantada (ha)", "ha", "informativo", "agro.plano", "Soma das áreas com data de plantio no mês"),
    ("Agricultura", "Custo de insumos e operações", "R$", "menor", "agro.operacoes", "Soma dos custos registrados no mês"),
    ("Agricultura", "Produtividade", "kg/ha ou unidade/ha", "maior", "agro.produtividade", "Produção ÷ área, agrupada por unidade e data de referência"),
    ("Financeiro", "Receita total", "R$", "maior", "contas.receber + caixa.entradas", "Receitas reconhecidas por competência"),
    ("Financeiro", "Despesas operacionais", "R$", "menor", "contas.pagar + caixa.saidas", "Despesas operacionais por competência"),
    ("Financeiro", "Resultado operacional", "R$", "maior", "financeiro", "Receitas − despesas operacionais"),
    ("Financeiro", "Investimentos", "R$", "informativo", "resumo.investimentos", "Soma dos investimentos registrados"),
    ("Financeiro", "Resultado final", "R$", "maior", "financeiro", "Resultado operacional − investimentos"),
    ("Financeiro", "Inadimplência (%)", "%", "menor", "contas.receber", "Saldo vencido e aberto ÷ contas com vencimento no mês"),
    ("Comercial", "Compradores ativos", "compradores", "maior", "vendas.entregas", "Quantidade de compradores com vendas no mês"),
    ("Comercial", "Concentração no maior cliente (%)", "%", "menor", "vendas.entregas", "Receita do maior comprador ÷ receita total de vendas"),
    ("Rebanho e saúde", "Total do rebanho", "animais", "informativo", "leite.dia", "Último total de rebanho registrado no mês"),
    ("Rebanho e saúde", "Ocorrências de mastite", "ocorrências", "menor", "rebanho.eventos", "Contagem de eventos classificados como Mastite"),
    ("Rebanho e saúde", "Partos", "partos", "informativo", "rebanho.eventos", "Contagem de eventos classificados como Parto"),
    ("Rebanho e saúde", "Taxa de prenhez (%)", "%", "maior", "rebanho.reproducao", "Diagnósticos Prenha ÷ diagnósticos Prenha e Vazia"),
    ("Rebanho e saúde", "Mortalidade", "animais", "menor", "rebanho.eventos", "Contagem de eventos classificados como Morte"),
    ("Pessoas", "Funcionários cadastrados", "pessoas", "informativo", "func.cadastro", "Quantidade no cadastro atual"),
    ("Pessoas", "Registros de falta", "faltas", "menor", "func.ocorrencias", "Contagem de ocorrências do tipo Falta"),
    ("Pessoas", "Custo de mão de obra", "R$", "menor", "func.obrigacoes", "Salários + adicionais − descontos por competência"),
    ("Pessoas", "Horas extras", "horas", "menor", "func.jornada", "Soma das horas extras informadas na jornada"),
    ("Manutenção", "Manutenções registradas", "ordens", "informativo", "maq.manutencoes", "Quantidade de manutenções no mês"),
    ("Manutenção", "Gasto com manutenção", "R$", "menor", "maq.manutencoes", "Soma dos custos de manutenção"),
    ("Manutenção", "Horas paradas", "h", "menor", "maq.paradas", "Soma do tempo parado registrado"),
    ("Estoque", "Itens abaixo do mínimo", "itens", "menor", "estoque.mov + estoque.conferencia", "Contagem por insumo e unidade com mínimo informado"),
]
def investimento(r): return "investimento" in r.get("categoria","").casefold()
def carregar(c):
    from .paginas import SECOES
    return {s: repo.ler(c, s) for s in SECOES}
def competencia(c, mes, d):
    do_mes = lambda s, k="data": [r for r in d[s] if (r.get(k) or "").startswith(mes)]
    receitas, despesas, avisos, usados = [], [], [], set()  # (valor, atividade)
    fora_invest = []
    for sec, data, quit_, caixa, destino in (("contas.receber","data_da_venda","data_recebida","caixa.entradas",receitas),
                                              ("contas.pagar","data_da_compra","data_de_pagamento","caixa.saidas",despesas)):
        sem_data = 0
        for t in d[sec]:
            # quitação antiga sem baixa: o lançamento manual correspondente conta uma vez só
            if t["situacao"] != "Pendente" and not financeiro.baixas(c, t["_id"]):
                par = next((x for x in d[caixa] if x["_id"] not in usados and x["data"] == t.get(quit_) and x["valor_r"] == t["valor_r"]
                            and not integracao.gerado(c, x["_id"])), None)
                if par: usados.add(par["_id"])
            v = c.execute("SELECT origem_secao FROM vinculo WHERE destino_id=?", (t["_id"],)).fetchone()
            if v and v[0] == "func.obrigacoes": continue
            if not t.get(data): sem_data += 1
            elif t[data].startswith(mes):
                (fora_invest if investimento(t) else destino).append((n(t,"valor_r"), t.get("atividade")))
        if sem_data: avisos.append(f"{sem_data} conta(s) em {sec} sem data de competência ficaram fora")
    for sec, destino in (("caixa.entradas",receitas), ("caixa.saidas",despesas)):
        for x in do_mes(sec):
            if x["_id"] in usados or integracao.gerado(c, x["_id"]) or c.execute("SELECT 1 FROM baixa WHERE caixa_id=?", (x["_id"],)).fetchone(): continue
            (fora_invest if investimento(x) else destino).append((n(x,"valor_r"), x.get("atividade")))
    for o in d["func.obrigacoes"]:
        if o["competencia"] == mes: despesas.append((n(o,"salario_diaria_r")+n(o,"adicionais_r")-n(o,"descontos_r"), o["atividade"]))
    if do_mes("func.salarios","data_do_pagamento"): avisos.append("Pagamentos salariais anteriores à integração não entram")
    if any(not integracao.vinculo(c, r["_id"]) for r in do_mes("vendas.entregas")): avisos.append("Há vendas sem integração fora da receita")
    if fora_invest: avisos.append("Lançamentos com categoria investimento ficaram fora das despesas; confira o quadro Investimentos")
    inv = do_mes("resumo.investimentos")
    rec, des, iv = sum((v for v,_ in receitas), Z), sum((v for v,_ in despesas), Z), total(inv,"valor_r")
    return {"tem": bool(receitas or despesas or inv), "receitas": rec, "despesas": des, "operacional": rec-des, "investimentos": iv,
            "final": rec-des-iv, "atividades": despesas, "avisos": avisos}
def resumo(c, mes):
    d = carregar(c); k = competencia(c, mes, d)
    out = {"Receitas (competência)": k["receitas"], "Despesas operacionais (competência)": k["despesas"], "Resultado operacional": k["operacional"],
           "Investimentos": k["investimentos"], "Resultado final": k["final"]}
    for v, a in k["atividades"]:
        chave = "Custo: " + (a or "Sem atividade"); out[chave] = out.get(chave, Z) + v
    caixa = calculos.resumo(4, mes, d)
    out.update({"Caixa: "+x: y for x, y in caixa.items()})
    if k["avisos"]: out["Atenção"] = "; ".join(k["avisos"])
    return out
def anterior(mes, q):
    a, m = map(int, mes.split("-")); i = a*12+m-1-q
    return f"{i//12:04d}-{i%12+1:02d}"
def comparativo(c, mes):
    d, out = carregar(c), []
    for q in range(3):
        m = anterior(mes, q); k = competencia(c, m, d); cx = calculos.resumo(4, m, d)
        tem = k["tem"] or cx["Entradas (R$)"] or cx["Saídas (R$)"]
        vals = (k["receitas"], k["despesas"], k["operacional"], k["investimentos"], cx["Saldo final (R$)"])
        out.append({"mes": m, "valores": [f"{v:.2f}" for v in vals] if tem else None, "incompleto": bool(k["avisos"])})
    return out
def indicadores(c, mes):
    d = carregar(c); k = competencia(c, mes, d); out = []
    do_mes = lambda s, x="data": [r for r in d[s] if (r.get(x) or "").startswith(mes)]
    metas = {(r["grupo"], r["indicador"].strip().casefold()): r for r in do_mes("ind.manual")}
    def add(grupo, nome, valor, nota="", incompleto=False):
        m = metas.pop((grupo, nome.casefold()), {})
        if valor is not None: valor = f"{Decimal(valor):.2f}"; estado = "Incompleto" if incompleto else "Calculado"
        elif m.get("resultado"): valor, estado, nota = m["resultado"], "Manual", ""
        else: estado = "Indisponível"
        dif = None
        try: dif = f"{Decimal(valor)-Decimal(m['meta'].replace(',','.')):.2f}"
        except Exception: pass
        out.append({"grupo": grupo, "indicador": nome, "resultado": valor, "meta": m.get("meta"), "diferenca": dif, "estado": estado, "nota": nota})
    dias = do_mes("leite.dia"); L = "Produção leiteira"; nd = calendar.monthrange(*map(int, mes.split("-")))[1]
    parcial = len(dias) < nd; obs = f"{len(dias)} de {nd} dias registrados" if parcial else ""
    leite = calculos.resumo(2, mes, d) if dias else {}
    for nome, chave in (("Produção total","Produção total (L)"),("Média diária","Média diária (L)"),("Média por vaca","Média por vaca (L/dia)")):
        add(L, nome, leite.get(chave), obs, parcial)
    preco = leite.get("Preço médio (R$/L)") if "Preço médio (R$/L)" in leite else None
    add(L, "Preço médio", preco, obs, parcial)
    despesa_leite = sum((v for v,a in k["atividades"] if a == LEITE), Z)
    litros = leite.get("Produção total (L)")
    tem_despesa_leite = any(a == LEITE for _, a in k["atividades"])
    custo = despesa_leite/litros if tem_despesa_leite and litros else None
    add(L, "Custo por litro", custo, "Despesas da pecuária leiteira ÷ litros. "+obs, parcial or bool(k["avisos"]))
    add(L, "Margem por litro", preco-custo if preco is not None and custo is not None else None, obs, parcial or bool(k["avisos"]))
    A = "Agricultura"; plano = [r for r in do_mes("agro.plano","data_plantio") if r.get("area_ha")]; ops = do_mes("agro.operacoes")
    add(A, "Área plantada (ha)", total(plano,"area_ha") if plano else None)
    add(A, "Custo de insumos e operações", total(ops,"custo_r") if ops else None)
    colhido = {}
    for r in do_mes("agro.colheita"):
        if r.get("quantidade_colhida"): colhido[r.get("unidade") or "sem unidade"] = colhido.get(r.get("unidade") or "sem unidade", Z)+n(r,"quantidade_colhida")
    for u, v in colhido.items(): add(A, f"Colheita ({u})", v)
    if not colhido: add(A, "Colheita", None)
    prod = do_mes("agro.produtividade", "data_de_referencia")
    prod_por_unidade = {}
    for r in prod:
        area, quantidade = n(r, "area_ha"), n(r, "producao_total")
        unidade = r.get("unidade") or "unidade não informada"
        if area > 0:
            prod_por_unidade[unidade] = prod_por_unidade.get(unidade, (Z, Z))
            a0, q0 = prod_por_unidade[unidade]
            prod_por_unidade[unidade] = (a0 + area, q0 + quantidade)
    if prod_por_unidade:
        for unidade, (area, quantidade) in prod_por_unidade.items():
            add(A, f"Produtividade ({unidade}/ha)", quantidade/area if area else None, "Produção total ÷ área informada")
    else: add(A, "Produtividade", None, "Informe data de referência, área e produção")
    F = "Financeiro"
    for nome, chave in (("Receita total","receitas"),("Despesas operacionais","despesas"),("Resultado operacional","operacional"),("Investimentos","investimentos"),("Resultado final","final")):
        add(F, nome, k[chave] if k["tem"] else None, "; ".join(k["avisos"]), bool(k["avisos"]))
    venc = do_mes("contas.receber","data_prevista_de_recebimento"); base = total(venc,"valor_r")
    atras = sum((n(t,"valor_r")-financeiro.pago(c, t["_id"]) for t in venc if t["data_prevista_de_recebimento"] < __import__("datetime").date.today().isoformat() and t["situacao"] != "Recebido"), Z)
    add(F, "Inadimplência (%)", atras*100/base if base else None, "Vencido e aberto ÷ contas com vencimento no mês")
    M = "Comercial"; vendas = do_mes("vendas.entregas")
    porc = {}
    for r in vendas: porc[integracao.nome(r["comprador"])] = porc.get(integracao.nome(r["comprador"]), Z)+calculos.linha("vendas.entregas", r)["Total (R$)"]
    add(M, "Compradores ativos", len(porc) if vendas else None)
    add(M, "Concentração no maior cliente (%)", max(porc.values())*100/sum(porc.values()) if porc and sum(porc.values()) else None)
    add(M, "Litros vendidos", leite.get("Litros vendidos"), obs, parcial)
    R = "Rebanho e saúde"; ev = do_mes("rebanho.eventos")
    ult = max(dias, key=lambda r: r["data"]) if dias else None
    add(R, "Total do rebanho", calculos.linha("leite.dia", ult)["Total do rebanho"] if ult else None, "Último dia registrado")
    add(R, "Ocorrências de mastite", sum(r.get("tipo_de_ocorrencia") == "Mastite" for r in ev) if ev else None, "Contagem por tipo estruturado")
    add(R, "Partos", sum(r.get("tipo_de_ocorrencia") == "Parto" for r in ev) if ev else None, "Contagem por tipo estruturado")
    diag = [r for r in do_mes("rebanho.reproducao", "cobertura_ia") if r.get("status") in ("Prenha", "Vazia")]
    add(R, "Taxa de prenhez (%)", sum(r.get("status") == "Prenha" for r in diag)*100/len(diag) if diag else None, "Diagnósticos prenha ÷ diagnósticos prenha e vazia")
    add(R, "Mortalidade", sum(r.get("tipo_de_ocorrencia") == "Morte" for r in ev) if ev else None, "Contagem de eventos classificados como morte")
    P = "Pessoas"; oc = do_mes("func.ocorrencias"); obr = [o for o in d["func.obrigacoes"] if o["competencia"] == mes]
    add(P, "Funcionários cadastrados", len(d["func.cadastro"]) or None, "Cadastro atual, não histórico")
    add(P, "Registros de falta", sum(r.get("tipo") == "Falta" for r in oc) if oc else None)
    add(P, "Custo de mão de obra", sum((n(o,"salario_diaria_r")+n(o,"adicionais_r")-n(o,"descontos_r") for o in obr), Z) if obr else None)
    jornadas = do_mes("func.jornada")
    add(P, "Horas extras", total(jornadas, "horas_extras_h") if any(r.get("horas_extras_h") not in (None, "") for r in jornadas) else None, "Soma das horas extras informadas na jornada")
    T = "Manutenção"; man = do_mes("maq.manutencoes"); par = [r for r in do_mes("maq.paradas") if r.get("tempo_parado_h")]
    add(T, "Manutenções registradas", len(man) if man else None)
    add(T, "Gasto com manutenção", total(man,"custo_r") if man else None)
    add(T, "Horas paradas", total(par,"tempo_parado_h") if par else None)
    saldos = {}
    for m in d["estoque.mov"]:
        if m["data"][:7] <= mes:
            key = (integracao.nome(m["insumo"]), integracao.nome(m["unidade"])); saldos[key] = saldos.get(key, Z)+n(m,"entrada")-n(m,"saida_uso")
    for (i, u), v in saldos.items(): add("Estoque", f"Saldo de {i} ({u})", v)
    if not saldos: add("Estoque", "Saldo", None)
    minimos = {}
    for r in sorted(d["estoque.conferencia"], key=lambda r: r["data"]):
        if r.get("estoque_minimo") and r["data"][:7] <= mes:
            chave = (integracao.nome(r["insumo"]), integracao.nome(r.get("unidade") or ""))
            minimos[chave] = n(r,"estoque_minimo")
    abaixo = sum(saldos.get(chave, Z) < minimo for chave, minimo in minimos.items()) if minimos else None
    add("Estoque", "Itens abaixo do mínimo", abaixo, "Comparação por insumo e unidade; só itens com mínimo informado", True)
    for (g, _), r in list(metas.items()): add(g, r["indicador"], None)
    # Enriquece os resultados com metadados e avaliação da meta.
    meta_catalogo = {(g, nome): (un, direcao, fonte, formula) for g,nome,un,direcao,fonte,formula in CATALOGO}
    for item in out:
        un, direcao, fonte, formula = meta_catalogo.get((item["grupo"], item["indicador"]), ("", "informativo", "registro manual", "Indicador cadastrado manualmente"))
        item.update({"unidade": un, "direcao": direcao, "fonte": fonte, "formula": formula})
        item["avaliacao"] = "Sem meta"
        try:
            resultado, meta = Decimal(str(item["resultado"]).replace(",", ".")), Decimal(str(item["meta"]).replace(",", "."))
            if direcao == "maior": item["avaliacao"] = "Dentro da meta" if resultado >= meta else "Abaixo da meta"
            elif direcao == "menor": item["avaliacao"] = "Dentro da meta" if resultado <= meta else "Acima da meta"
            else: item["avaliacao"] = "Meta informativa"
        except Exception:
            if item["estado"] == "Indisponível": item["avaliacao"] = "Aguardando dados"
            elif item["estado"] == "Incompleto": item["avaliacao"] = "Dados incompletos"
    return out
