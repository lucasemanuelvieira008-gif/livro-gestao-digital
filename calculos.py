from decimal import Decimal as D
def n(r, k): return D(str(r.get(k) or 0))
def total(rows, k): return sum((n(r, k) for r in rows), D(0))
def linha(sec, r):
    """Campos calculados de um registro."""
    if sec == "leite.dia":
        vacas = n(r,"vacas_em_lactacao") + n(r,"vacas_secas")
        geral = vacas + sum(n(r,k) for k in ("novilhas","bezerras","bezerros","touros","outros_animais"))
        return {"Total do dia (L)": n(r,"manha_l")+n(r,"tarde_l"), "Total de vacas": vacas, "Total do rebanho": geral}
    if sec == "func.salarios":
        return {"Líquido (R$)": n(r,"salario_diaria_r")+n(r,"adicionais_r")-n(r,"descontos_r")-n(r,"adiantamentos_r")}
    if sec == "vendas.entregas":
        return {"Total (R$)": (n(r,"quantidade")*n(r,"preco_unit_r")).quantize(D("0.01"))}
    return {}
def saldos_estoque(rows):
    saldo, out = {}, {}
    for r in sorted(rows, key=lambda r: (r["data"], r["_criado"])):
        k = (r["insumo"].strip().lower(), r["unidade"].strip().lower())
        saldo[k] = saldo.get(k, D(0)) + n(r,"entrada") - n(r,"saida_uso")
        out[r["_id"]] = saldo[k]
    return out
def resumo(pagina, mes, dados):
    """dados: {secao: [registros]}; mes: 'AAAA-MM'."""
    do_mes = lambda s: [r for r in dados.get(s, []) if r.get("data","").startswith(mes)]
    if pagina == 2:
        dias = do_mes("leite.dia")
        prod = total(dias,"manha_l")+total(dias,"tarde_l")
        vacas = total(dias,"vacas_em_lactacao")
        ndias = len({r["data"] for r in dias})
        receita = sum((n(r,"venda_l")*n(r,"preco_r_l") for r in dias), D(0))
        faturado = sum((n(r,"venda_l") for r in dias if r.get("preco_r_l")), D(0))
        destinos = ("venda_l","consumo_proprio_l","outros_usos_l","leite_descartado_l")
        difer = [r["data"] for r in dias if sum(n(r,k) for k in destinos) != n(r,"manha_l")+n(r,"tarde_l")]
        out = {"Produção total (L)": prod, "Média diária (L)": prod/ndias if ndias else 0,
          "Média por vaca (L/dia)": prod/vacas if vacas else 0, "Litros vendidos": total(dias,"venda_l"),
          "Consumo próprio (L)": total(dias,"consumo_proprio_l"), "Outros usos (L)": total(dias,"outros_usos_l"),
          "Descartado (L)": total(dias,"leite_descartado_l"), "Total aproveitável (L)": prod-total(dias,"leite_descartado_l"),
          "Preço médio (R$/L)": receita/faturado if faturado else 0, "Receita bruta (R$)": receita}
        if difer: out["Atenção: destino difere da produção em"] = ", ".join(sorted(difer))
        return out
    if pagina in (4, 11):
        ini = total(dados.get("caixa.abertura", []), "saldo_inicial_r")
        antes = lambda s: total([r for r in dados.get(s, []) if r["data"][:7] < mes], "valor_r")
        ant = ini + antes("caixa.entradas") - antes("caixa.saidas")
        ent, sai = total(do_mes("caixa.entradas"),"valor_r"), total(do_mes("caixa.saidas"),"valor_r")
        out = {"Saldo anterior (R$)": ant, "Entradas (R$)": ent, "Saídas (R$)": sai, "Saldo final (R$)": ant+ent-sai}
        if pagina == 11:
            for r in do_mes("caixa.saidas"):
                k = "Pago no caixa: " + (r.get("atividade") or "Sem atividade")
                out[k] = out.get(k, D(0)) + n(r,"valor_r")
        return out
    if pagina == 9:
        return {"Total de vendas (R$)": sum((linha("vendas.entregas", r)["Total (R$)"] for r in do_mes("vendas.entregas")), D(0))}
    return {}
