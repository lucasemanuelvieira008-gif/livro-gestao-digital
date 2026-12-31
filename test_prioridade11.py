from tests.test_livro import cli, novo
from pathlib import Path
M = "2026-11"
def inds(c): return {x["indicador"]: x for x in c.get("/api/indicadores?mes="+M).json()}

def test_produtividade_agricola_por_data_area_e_unidade(cli):
    novo(cli,"agro.produtividade",data_de_referencia=M+"-12",cultura="Milho",area_ha="4",producao_total="32",unidade="sacas")
    novo(cli,"agro.produtividade",data_de_referencia=M+"-20",cultura="Milho",area_ha="2",producao_total="18",unidade="sacas")
    i=inds(cli)["Produtividade (sacas/ha)"]
    assert i["resultado"] == "8.33" and i["estado"] == "Calculado"

def test_eventos_rebanho_classificados(cli):
    novo(cli,"rebanho.eventos",data=M+"-02",animal="V1",tipo_de_ocorrencia="Mastite",ocorrencia="Tratamento")
    novo(cli,"rebanho.eventos",data=M+"-03",animal="V2",tipo_de_ocorrencia="Parto",ocorrencia="Nascimento")
    novo(cli,"rebanho.eventos",data=M+"-04",animal="V3",tipo_de_ocorrencia="Morte",ocorrencia="Óbito")
    i=inds(cli)
    assert i["Ocorrências de mastite"]["resultado"] == "1.00"
    assert i["Partos"]["resultado"] == "1.00"
    assert i["Mortalidade"]["resultado"] == "1.00"

def test_taxa_prenhez_com_diagnosticos(cli):
    novo(cli,"rebanho.reproducao",animal="V1",cobertura_ia=M+"-01",status="Prenha")
    novo(cli,"rebanho.reproducao",animal="V2",cobertura_ia=M+"-02",status="Vazia")
    novo(cli,"rebanho.reproducao",animal="V3",cobertura_ia=M+"-03",status="Prenha")
    assert inds(cli)["Taxa de prenhez (%)"]["resultado"] == "66.67"

def test_horas_extras_na_jornada(cli):
    novo(cli,"func.jornada",data=M+"-01",funcionario="Ana",horas_extras_h="2.5")
    novo(cli,"func.jornada",data=M+"-02",funcionario="Ana",horas_extras_h="1.5")
    assert inds(cli)["Horas extras"]["resultado"] == "4.00"

def test_migracao_5_para_6_preserva_dados_e_cria_backup(tmp_path):
    import sqlite3
    from livro import migrar
    db = tmp_path / "v5.db"
    c = sqlite3.connect(db, isolation_level=None)
    c.executescript((migrar.PASTA / "001_inicial.sql").read_text(encoding="utf-8"))
    migrar.script(c, "002_setores.sql")
    migrar.script(c, "003_financeiro.sql")
    migrar.script(c, "004_integracao.sql")
    c.execute("ALTER TABLE registro RENAME TO registro_legado")
    migrar.script(c, "005_anexos.sql")
    c.execute("INSERT INTO usuario(nome,senha,perfil) VALUES(?,?,?)", ("admin", "salt$hash", "Administrador"))
    c.execute("INSERT INTO rebanho_eventos(id,data,animal,ocorrencia) VALUES('e1','2026-12-01','Vaca 1','Observação antiga')")
    c.execute("INSERT INTO agro_produtividade(id,cultura,area_ha,producao_total,unidade) VALUES('a1','Milho','2','10','sacas')")
    c.execute("INSERT INTO func_jornada(id,data,funcionario) VALUES('j1','2026-12-01','Ana')")
    c.close()
    r = migrar.migrar(db)
    assert r["integridade"] == "ok"
    assert Path(r["backup"]).exists()
    c = sqlite3.connect(db)
    assert c.execute("PRAGMA user_version").fetchone()[0] == 6
    assert c.execute("SELECT ocorrencia,tipo_de_ocorrencia FROM rebanho_eventos WHERE id='e1'").fetchone() == ('Observação antiga', None)
    assert c.execute("SELECT producao_total,data_de_referencia FROM agro_produtividade WHERE id='a1'").fetchone() == ('10', None)
    assert c.execute("SELECT funcionario,horas_extras_h FROM func_jornada WHERE id='j1'").fetchone() == ('Ana', None)
    c.close()
