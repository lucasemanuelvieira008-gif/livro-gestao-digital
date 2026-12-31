import sqlite3, uuid, pytest
from livro import app as A, migrar
from tests.test_livro import cli, novo

def conta(c, valor="100"):
    return novo(c,"contas.pagar",descricao="Ração",fornecedor_prestador="Loja",atividade="Pecuária leiteira",valor_r=valor,data_de_vencimento="2026-01-10",situacao="Pago")
def baixar(c, t, valor, chave=None, **x):
    return c.post(f"/api/baixas/contas.pagar/{t}", json={"chave":chave or str(uuid.uuid4()),"data":"2026-01-05","valor":valor, **x})
def caixa(c): return c.get("/api/s/caixa.saidas").json()["itens"]
def test_baixa_parcial_total_idempotente_estorno(cli):
    t = conta(cli); item = lambda: cli.get("/api/s/contas.pagar").json()["itens"][0]
    assert item()["situacao"] == "Pendente"
    k = str(uuid.uuid4())
    assert baixar(cli,t,"30",k).status_code == 200 and baixar(cli,t,"30",k).json()["repetida"]
    assert len(caixa(cli)) == 1 and item()["situacao"] == "Parcial"
    assert baixar(cli,t,"70.01").status_code == 422
    assert baixar(cli,t,"70").status_code == 200 and item()["situacao"] == "Pago"
    cid = caixa(cli)[0]["_id"]
    assert cli.delete(f"/api/s/caixa.saidas/{cid}?versao=1").status_code == 409
    assert cli.delete(f"/api/s/contas.pagar/{t}?versao={item()['_versao']}").status_code == 409
    for b in cli.get("/api/baixas/"+t).json(): assert cli.post("/api/estornar/"+b["id"]).status_code == 200
    assert caixa(cli) == [] and item()["situacao"] == "Pendente"
    assert cli.get("/api/vencimentos").json()[0]["alerta"] == "Vencida"
    assert cli.get("/api/resumo/5?mes=2026-01").json()["Saldo a pagar (R$)"] == "100.00"
def test_alerta_lancamento_manual(cli):
    t = conta(cli)
    novo(cli,"caixa.saidas",data="2026-01-05",descricao="x",categoria="c",atividade="Agricultura",valor_r="100")
    assert baixar(cli,t,"100").status_code == 409 and len(caixa(cli)) == 1
    assert baixar(cli,t,"100",confirmar=True).status_code == 200

def banco_v1(p, dados='{"nome_da_maquina":"T","tipo":"x"}'):
    c = sqlite3.connect(p); c.executescript((migrar.PASTA/"001_inicial.sql").read_text(encoding="utf-8"))
    c.execute("INSERT INTO registro(id,secao,dados) VALUES('a','maq.cadastro',?)",(dados,)); c.commit(); c.close()
def test_migracao_e_recusa_de_repeticao(tmp_path):
    banco_v1(tmp_path/"v.db"); r = migrar.migrar(tmp_path/"v.db")
    assert r["integridade"] == "ok" and r["por_secao"] == {"maq.cadastro":1}
    c = sqlite3.connect(tmp_path/"v.db")
    assert c.execute("PRAGMA user_version").fetchone()[0] == 6
    assert c.execute("SELECT COUNT(*) FROM maq_cadastro").fetchone()[0] == 1
    assert c.execute("SELECT COUNT(*) FROM anexos").fetchone()[0] == 0
    c.close()
    assert "Nada a migrar" in migrar.migrar(tmp_path/"v.db")["mensagem"]
def test_falha_desfaz_tudo(tmp_path):
    banco_v1(tmp_path/"v.db", '{"nome_da_maquina":"T","tipo":"x","extra":"1"}')
    with pytest.raises(ValueError): migrar.migrar(tmp_path/"v.db")
    c = sqlite3.connect(tmp_path/"v.db")
    assert c.execute("PRAGMA user_version").fetchone()[0] == 1 and c.execute("SELECT COUNT(*) FROM registro").fetchone()[0] == 1
    assert not c.execute("SELECT 1 FROM sqlite_master WHERE name='maq_cadastro'").fetchone()
def test_quitada_antiga_nao_perde_dados_nem_duplica(cli):
    t = conta(cli)
    with A.db() as c: c.execute("UPDATE contas_pagar SET situacao='Pago', data_de_pagamento='2026-01-04' WHERE id=?", (t,))
    d = {k:v for k,v in cli.get("/api/s/contas.pagar").json()["itens"][0].items() if k[0]!="_"}
    assert cli.put(f"/api/s/contas.pagar/{t}?versao=1", json=d).status_code == 200
    r = cli.get("/api/s/contas.pagar").json()["itens"][0]
    assert (r["situacao"], r["data_de_pagamento"]) == ("Pago","2026-01-04")
    assert baixar(cli,t,"100").status_code == 409 and caixa(cli) == []
