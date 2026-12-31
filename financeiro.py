import json, time, uuid
from datetime import date, timedelta
from decimal import Decimal
from fastapi import HTTPException
from . import repo
TITULOS = {"contas.receber": ("data_prevista_de_recebimento","data_recebida","Recebido","caixa.entradas","cliente_comprador"),
           "contas.pagar": ("data_de_vencimento","data_de_pagamento","Pago","caixa.saidas","fornecedor_prestador")}
def baixas(c, tid): return [dict(r) for r in c.execute("SELECT * FROM baixa WHERE titulo_id=? ORDER BY data, criado_em", (tid,))]
def pago(c, tid): return Decimal(sum(b["valor"] for b in baixas(c, tid) if not b["estornada_em"]))/100
def titulo(c, sec, tid):
    t = next((r for r in repo.ler(c, sec) if r["_id"] == tid), None)
    if not t: raise HTTPException(404, "Conta não encontrada")
    return t
def situacao(c, sec, d, tid, antigo=None):
    """Situação e data de quitação derivam somente das baixas ativas."""
    _, campo_data, quitado, _, _ = TITULOS[sec]
    if antigo and not baixas(c, tid):  # quitação anterior às baixas é preservada
        d["situacao"] = antigo["situacao"]; d.pop(campo_data, None)
        if antigo.get(campo_data): d[campo_data] = antigo[campo_data]
        return d
    p = pago(c, tid)
    if p > Decimal(d["valor_r"]): raise HTTPException(409, "O valor não pode ficar abaixo do que já foi baixado")
    d["situacao"] = quitado if p == Decimal(d["valor_r"]) else "Parcial" if p else "Pendente"
    d.pop(campo_data, None)
    if d["situacao"] == quitado: d[campo_data] = max(b["data"] for b in baixas(c, tid) if not b["estornada_em"])
    return d
def gravar(c, sec, t):
    repo.atualizar(c, sec, t["_id"], situacao(c, sec, t, t["_id"]))
def dar_baixa(c, usuario, sec, tid, chave, data, valor, forma, confirmar, auditar):
    if c.execute("SELECT 1 FROM baixa WHERE id=?", (chave,)).fetchone(): return {"id": chave, "repetida": True}
    t = titulo(c, sec, tid); _, _, _, caixa, pessoa = TITULOS[sec]
    if not data or date.fromisoformat(data) > date.today(): raise HTTPException(422, "Informe uma data que não seja futura")
    if not 0 < valor <= Decimal(t["valor_r"]) - pago(c, tid): raise HTTPException(422, "Valor maior que o saldo em aberto ou inválido")
    if not confirmar and t["situacao"] != "Pendente" and not baixas(c, tid):
        raise HTTPException(409, "DUPLICIDADE: conta antiga já marcada como quitada; confira o caixa")
    if not confirmar:
        manual = any(r["data"] == data and Decimal(r["valor_r"]) == valor and not c.execute("SELECT 1 FROM baixa WHERE caixa_id=?", (r["_id"],)).fetchone()
                     for r in repo.ler(c, caixa))
        if manual: raise HTTPException(409, "DUPLICIDADE: já há lançamento manual no caixa com esta data e valor")
    lanc = {"data": data, "descricao": f"{t['descricao']} ({t[pessoa]})", "valor_r": str(valor)}
    if sec == "contas.receber":
        lanc.update(origem=t.get("origem") if t.get("origem") in ("Leite","Agricultura") else "Outros", forma_de_recebimento=forma)
    else: lanc.update(categoria=t.get("categoria") or "Sem categoria", atividade=t["atividade"], forma_de_pagamento=forma)
    cid = str(uuid.uuid4())
    repo.inserir(c, caixa, cid, lanc, criado_por=usuario["nome"], criado_em=time.time(), origem="baixa")
    c.execute("INSERT INTO baixa VALUES(?,?,?,?,?,?,?,?,?,?,NULL,NULL)",
              (chave, sec, tid, data, int(valor*100), forma, caixa, cid, usuario["nome"], time.time()))
    gravar(c, sec, t)
    auditar(c, usuario, "baixa", tid, None, json.dumps({"baixa": chave, "valor": str(valor), "data": data}))
    return {"id": chave}
def estornar(c, usuario, bid, auditar):
    b = c.execute("SELECT * FROM baixa WHERE id=? AND estornada_em IS NULL", (bid,)).fetchone()
    if not b: raise HTTPException(404, "Baixa não encontrada ou já estornada")
    c.execute("UPDATE baixa SET estornada_em=?, estornada_por=? WHERE id=?", (time.time(), usuario["nome"], bid))
    repo.apagar(c, b["caixa_secao"], b["caixa_id"])
    gravar(c, b["titulo_secao"], titulo(c, b["titulo_secao"], b["titulo_id"]))
    auditar(c, usuario, "estorno", b["titulo_id"], json.dumps(dict(b)), None)
def vencimentos(c):
    limite, hoje, out = (date.today()+timedelta(30)).isoformat(), date.today().isoformat(), []
    for sec, (venc, _, quitado, _, pessoa) in TITULOS.items():
        for t in repo.ler(c, sec):
            # registros antigos marcados como quitados sem baixa são sinalizados, nunca lançados sozinhos
            sem_baixa = t["situacao"] != "Pendente" and not baixas(c, t["_id"])
            saldo = Decimal(t["valor_r"]) - pago(c, t["_id"])
            if saldo > 0 and (t[venc] <= limite or sem_baixa):
                out.append({"tipo": "Receber" if sec == "contas.receber" else "Pagar", "data": t[venc], "descricao": t["descricao"], "pessoa": t[pessoa],
                  "saldo": f"{saldo:.2f}", "alerta": "Conferir: marcado como quitado sem baixa" if sem_baixa else "Vencida" if t[venc] < hoje else ""})
    return sorted(out, key=lambda x: x["data"])
def resumo(c, mes):
    out = {}
    for sec, (venc, _, quitado, _, _) in TITULOS.items():
        ts = [t for t in repo.ler(c, sec) if t[venc].startswith(mes)]
        total, feito = sum((Decimal(t["valor_r"]) for t in ts), Decimal(0)), sum((pago(c, t["_id"]) for t in ts), Decimal(0))
        nome, verbo = ("a receber", "recebido") if sec == "contas.receber" else ("a pagar", "pago")
        out.update({f"Total {nome} (R$)": total, f"Total {verbo} (R$)": feito, f"Saldo {nome} (R$)": total-feito})
    return out
