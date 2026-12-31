import uuid
from livro import app as A, migrar
from tests.test_livro import cli, novo
M = "2026-11"
def itens(c, s): return c.get("/api/s/"+s).json()["itens"]
def venda(c, cond, **x):
    return c.post("/api/s/vendas.entregas", json=dict(data=M+"-10",comprador="Laticínio",produto="Leite",quantidade="100",preco_unit_r="2",condicao_de_venda=cond,vencimento=M+"-30",**x))
def baixa(c, t, valor, sec="contas.receber", data=M+"-20"):
    return c.post(f"/api/baixas/{sec}/{t}", json={"chave":str(uuid.uuid4()),"data":data,"valor":valor})
def estornar_tudo(c, t):
    for b in c.get("/api/baixas/"+t).json():
        if not b["estornada_em"]: assert c.post("/api/estornar/"+b["id"]).status_code == 200
def res(c, m=M): return c.get("/api/resumo/11?mes="+m).json()
def test_venda_a_vista_estorno_e_exclusao(cli):
    assert venda(cli,"À vista").status_code == 200
    v = itens(cli,"vendas.entregas")[0]; t = v["_titulo"]["_id"]
    assert len(itens(cli,"caixa.entradas")) == 1 and v["_calc"]["Situação"] == "Recebido"
    assert res(cli)["Receitas (competência)"] == "200.00"
    assert cli.delete(f"/api/s/vendas.entregas/{v['_id']}?versao=1").status_code == 409
    assert cli.delete(f"/api/s/contas.receber/{t}?versao=2").status_code == 409
    estornar_tudo(cli,t); assert itens(cli,"caixa.entradas") == []
    assert cli.delete(f"/api/s/vendas.entregas/{v['_id']}?versao=1").status_code == 200
    assert itens(cli,"contas.receber") == [] and res(cli)["Receitas (competência)"] == "0.00"
    with A.db() as c: assert c.execute("SELECT COUNT(*) FROM auditoria WHERE acao='estorno'").fetchone()[0] == 1
def test_venda_a_prazo_competencia_x_caixa_e_duplicidade(cli):
    assert venda(cli,"A prazo").status_code == 200
    t = itens(cli,"contas.receber")[0]["_id"]
    assert itens(cli,"caixa.entradas") == [] and res(cli)["Caixa: Entradas (R$)"] == "0.00"
    assert baixa(cli,t,"50").status_code == 200 and baixa(cli,t,"150").status_code == 200
    assert baixa(cli,t,"1").status_code == 422
    r = res(cli); assert (r["Receitas (competência)"], r["Caixa: Entradas (R$)"]) == ("200.00","200.00")
    d = dict(data_da_venda=M+"-10",descricao="x",cliente_comprador="laticínio",valor_r="200",data_prevista_de_recebimento=M+"-30",situacao="Pendente")
    assert cli.post("/api/s/contas.receber",json=d).status_code == 409
def test_salario_adiantamento_parcial_total(cli):
    o = dict(data_de_vencimento=M+"-30",competencia=M,funcionario="Ana",atividade="Pecuária leiteira",salario_diaria_r="2000",adicionais_r="100",descontos_r="50")
    novo(cli,"func.obrigacoes",**o)
    assert cli.post("/api/s/func.obrigacoes",json=o).status_code == 409
    a = novo(cli,"func.adiantamentos",data=M+"-05",funcionario="ana",valor_r="300",competencia=M,atividade="Pecuária leiteira")
    x = itens(cli,"func.obrigacoes")[0]; t = x["_titulo"]["_id"]
    assert x["_calc"]["Líquido a pagar (R$)"] == "1750.00"
    assert baixa(cli,t,"1000","contas.pagar").status_code == 200
    assert baixa(cli,t,"750","contas.pagar").status_code == 200 and baixa(cli,t,"1","contas.pagar").status_code == 422
    r = res(cli)
    assert (r["Despesas operacionais (competência)"], r["Caixa: Saídas (R$)"]) == ("2050.00","2050.00")
    assert cli.delete(f"/api/s/func.adiantamentos/{a}?versao=1").status_code == 200  # reabre saldo de 300
    assert itens(cli,"func.obrigacoes")[0]["_calc"]["Saldo (R$)"] == "300.00"
    estornar_tudo(cli,t); assert itens(cli,"caixa.saidas") == []
    assert len(cli.get("/api/extrato?nome=Ana").json()) == 3
def test_investimento_e_comparativo(cli):
    novo(cli,"resumo.investimentos",data=M+"-01",descricao="Ordenhadeira",atividade="Pecuária leiteira",valor_r="500")
    r = res(cli); assert (r["Despesas operacionais (competência)"], r["Resultado final"]) == ("0.00","-500.00")
    v = cli.get("/api/comparativo?mes=2027-01").json()
    assert [m["mes"] for m in v] == ["2027-01","2026-12",M] and v[0]["valores"] is None and v[2]["valores"][3] == "500.00"
def test_indicadores_nao_inventam(cli):
    i = {x["indicador"]: x for x in cli.get("/api/indicadores?mes="+M).json()}
    assert i["Produção total"]["estado"] == "Indisponível" and i["Produção total"]["resultado"] is None
    novo(cli,"leite.dia",data=M+"-01",vacas_em_lactacao="10",manha_l="100")
    novo(cli,"ind.manual",data=M+"-01",grupo="Produção leiteira",indicador="Produção total",meta="150")
    i = {x["indicador"]: x for x in cli.get("/api/indicadores?mes="+M).json()}
    assert (i["Produção total"]["estado"], i["Produção total"]["diferenca"]) == ("Incompleto","-50.00")
    assert i["Custo por litro"]["resultado"] is None
def test_migracao_3_para_4(tmp_path):
    import sqlite3
    c = sqlite3.connect(tmp_path/"v3.db", isolation_level=None)
    c.executescript((migrar.PASTA/"001_inicial.sql").read_text(encoding="utf-8"))
    migrar.script(c,"002_setores.sql"); migrar.script(c,"003_financeiro.sql")
    c.execute("INSERT INTO maq_cadastro(id,nome_da_maquina,tipo) VALUES('a','T','x')"); c.close()
    r = migrar.migrar(tmp_path/"v3.db")
    assert r["integridade"] == "ok" and r["preservado"]["maq_cadastro"] == 1
    c = sqlite3.connect(tmp_path/"v3.db")
    assert c.execute("PRAGMA user_version").fetchone()[0] == 6
