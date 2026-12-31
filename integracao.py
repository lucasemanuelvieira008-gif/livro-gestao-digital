"""Venda/obrigação -> conta -> baixa -> caixa. Adiantamento -> caixa. Um vínculo por origem."""
import re, time, uuid
from datetime import date
from decimal import Decimal
from fastapi import HTTPException
from . import repo, financeiro, calculos
n = calculos.n
ORIGENS = ("vendas.entregas", "func.obrigacoes", "func.adiantamentos")
def nome(s): return s.strip().casefold()
def vinculo(c, origem_id): return c.execute("SELECT * FROM vinculo WHERE origem_id=?", (origem_id,)).fetchone()
def gerado(c, rid): return c.execute("SELECT 1 FROM vinculo WHERE destino_id=?", (rid,)).fetchone()
def criar_destino(c, s, sec, origem_id, destino, d):
    did = str(uuid.uuid4())
    repo.inserir(c, destino, did, d, criado_por=s["nome"], criado_em=time.time(), origem="integracao")
    c.execute("INSERT INTO vinculo VALUES(?,?,?,?)", (sec, origem_id, destino, did))
    return did
def adiantado(c, funcionario, comp):
    return sum((n(a,"valor_r") for a in repo.ler(c,"func.adiantamentos")
                if a.get("competencia") == comp and nome(a["funcionario"]) == nome(funcionario)), Decimal(0))
def liquido(c, o):
    return n(o,"salario_diaria_r")+n(o,"adicionais_r")-n(o,"descontos_r")-adiantado(c, o["funcionario"], o["competencia"])
def venda_manual_igual(c, d, total):
    return any(t.get("data_da_venda") == d["data"] and nome(t["cliente_comprador"]) == nome(d["comprador"]) and n(t,"valor_r") == total
               and not gerado(c, t["_id"]) for t in repo.ler(c,"contas.receber"))
def validar(sec, d, novo):
    if sec in ("func.obrigacoes","func.adiantamentos") and d.get("competencia"):
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", d["competencia"]): raise HTTPException(422, "Competência no formato AAAA-MM")
    if novo and sec == "func.adiantamentos" and not (d.get("competencia") and d.get("atividade")):
        raise HTTPException(422, "Informe competência e atividade do adiantamento")
    if novo and sec == "vendas.entregas":
        if not d.get("condicao_de_venda"): raise HTTPException(422, "Informe a condição de venda")
        if d["condicao_de_venda"] == "A prazo" and not d.get("vencimento"): raise HTTPException(422, "Venda a prazo exige vencimento")
def titulo_salario(c, s, o):
    """Cria, ajusta ou remove a conta a pagar da obrigação."""
    v = vinculo(c, o["_id"]); valor = liquido(c, o)
    if valor < 0: raise HTTPException(409, "Adiantamentos e descontos superam o salário da competência")
    if not valor:
        if v:
            if financeiro.pago(c, v["destino_id"]): raise HTTPException(409, "Já há pagamento: estorne antes")
            repo.apagar(c, "contas.pagar", v["destino_id"]); c.execute("DELETE FROM vinculo WHERE origem_id=?", (o["_id"],))
        return
    campos = dict(descricao="Salário "+o["competencia"], fornecedor_prestador=o["funcionario"], categoria="Salários", atividade=o["atividade"],
                  valor_r=str(valor), data_de_vencimento=o["data_de_vencimento"], data_da_compra=o["competencia"]+"-01")
    if v: financeiro.gravar(c, "contas.pagar", dict(financeiro.titulo(c,"contas.pagar",v["destino_id"]), **campos))
    else: criar_destino(c, s, "func.obrigacoes", o["_id"], "contas.pagar", dict(campos, situacao="Pendente"))
def sincronizar(c, s, sec, rid, novo, confirmar, auditar):
    """Chamado depois de gravar a origem, na mesma transação."""
    r = next(x for x in repo.ler(c, sec) if x["_id"] == rid); v = vinculo(c, rid)
    if sec == "vendas.entregas":
        if not novo and not v: return  # venda anterior à integração: nunca lança sozinha
        total = calculos.linha(sec, r)["Total (R$)"]; prazo = r["condicao_de_venda"] == "A prazo"
        if total <= 0: raise HTTPException(422, "O total da venda deve ser maior que zero")
        if not confirmar and venda_manual_igual(c, r, total): raise HTTPException(409, "DUPLICIDADE: já há conta a receber manual igual a esta venda")
        campos = dict(data_da_venda=r["data"], descricao="Venda: "+r["produto"], cliente_comprador=r["comprador"], valor_r=str(total),
                      origem="Leite" if "leite" in r["produto"].casefold() else "Outros",
                      data_prevista_de_recebimento=r.get("vencimento") if prazo else r["data"])
        if v:
            t = financeiro.titulo(c, "contas.receber", v["destino_id"])
            if financeiro.pago(c, t["_id"]): raise HTTPException(409, "Venda com recebimento: estorne antes de alterar")
            financeiro.gravar(c, "contas.receber", dict(t, **campos))
        else:
            tid = criar_destino(c, s, sec, rid, "contas.receber", dict(campos, situacao="Pendente"))
            if not prazo:
                financeiro.dar_baixa(c, s, "contas.receber", tid, str(uuid.uuid4()), r["data"], total,
                                     r.get("forma_de_pagamento") or "Dinheiro", confirmar, auditar)
    elif sec == "func.obrigacoes":
        igual = [o for o in repo.ler(c, sec) if o["_id"] != rid and nome(o["funcionario"]) == nome(r["funcionario"]) and o["competencia"] == r["competencia"]]
        if igual: raise HTTPException(409, "Já existe obrigação deste funcionário na competência")
        if v and financeiro.pago(c, v["destino_id"]):
            t = financeiro.titulo(c, "contas.pagar", v["destino_id"])
            if nome(t["fornecedor_prestador"]) != nome(r["funcionario"]) or t["data_da_compra"][:7] != r["competencia"]:
                raise HTTPException(409, "Obrigação com pagamento: estorne antes de trocar funcionário ou competência")
        titulo_salario(c, s, r)
    elif sec == "func.adiantamentos":
        if not novo and not v: return
        if r["data"] > date.today().isoformat(): raise HTTPException(422, "Adiantamento não pode ter data futura")
        campos = dict(data=r["data"], descricao="Adiantamento: "+r["funcionario"], categoria="Salários", atividade=r["atividade"],
                      valor_r=r["valor_r"], forma_de_pagamento=r.get("forma_de_pagamento") or "Outros")
        if v: repo.atualizar(c, "caixa.saidas", v["destino_id"], campos)
        else: criar_destino(c, s, sec, rid, "caixa.saidas", campos)
        ressincronizar(c, s)
def ressincronizar(c, s):
    for o in repo.ler(c, "func.obrigacoes"): titulo_salario(c, s, o)
def antes_de_excluir(c, s, sec, rid):
    v = vinculo(c, rid)
    if not v: return
    if v["destino_secao"] == "caixa.saidas":
        if s["perfil"] != "Administrador": raise HTTPException(403, "Somente o Administrador estorna um adiantamento")
    elif financeiro.pago(c, v["destino_id"]): raise HTTPException(409, "Estorne as baixas antes de excluir")
    repo.apagar(c, v["destino_secao"], v["destino_id"])
def detalhes(c, sec, r):
    v = vinculo(c, r["_id"])
    out = {}
    if sec == "func.obrigacoes":
        out = {"Adiantado (R$)": adiantado(c, r["funcionario"], r["competencia"]), "Líquido a pagar (R$)": liquido(c, r)}
    if v and v["destino_secao"] in financeiro.TITULOS:
        t = financeiro.titulo(c, v["destino_secao"], v["destino_id"]); p = financeiro.pago(c, t["_id"])
        out.update({"Pago/recebido (R$)": p, "Saldo (R$)": n(t,"valor_r")-p, "Situação": t["situacao"]})
        r["_titulo"] = {"sec": v["destino_secao"], "_id": t["_id"], "descricao": t["descricao"]}
    elif sec == "vendas.entregas": out["Situação"] = "Sem integração (registro anterior)"
    return out
def extrato(c, funcionario):
    meu = lambda s: [r for r in repo.ler(c, s) if nome(r["funcionario"]) == nome(funcionario)]
    out = []
    for o in meu("func.obrigacoes"):
        out.append((o["competencia"]+"-01", f"Obrigação {o['competencia']} (líquido)", liquido(c, o)))
        v = vinculo(c, o["_id"])
        if v: out += [(b["data"], "Pagamento" + (" estornado" if b["estornada_em"] else ""), Decimal(b["valor"])/100) for b in financeiro.baixas(c, v["destino_id"])]
    out += [(a["data"], "Adiantamento", n(a,"valor_r")) for a in meu("func.adiantamentos")]
    return [{"data": d, "tipo": t, "valor": f"{v:.2f}"} for d, t, v in sorted(out)]
