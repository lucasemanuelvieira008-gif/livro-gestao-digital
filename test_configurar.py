import sqlite3
from configurar import pedir_senha, preparar
from livro import app as A


def test_pedir_senha_confirma_e_repete_quando_diverge(monkeypatch):
    valores = iter(["senha123", "outra123", "senhaSegura123", "senhaSegura123"])
    monkeypatch.setattr("configurar.ler_senha", lambda prompt: next(valores))
    assert pedir_senha() == "senhaSegura123"


def test_primeira_configuracao_cria_administrador(monkeypatch, tmp_path):
    monkeypatch.setenv("LIVRO_DB", str(tmp_path / "novo.db"))
    monkeypatch.setattr("builtins.input", lambda prompt="": "admin")
    monkeypatch.setattr("configurar.pedir_senha", lambda: "senhaSegura123")
    preparar()
    with sqlite3.connect(A.caminho()) as c:
        row = c.execute("SELECT nome, perfil, senha FROM usuario").fetchone()
    assert row[0:2] == ("admin", "Administrador")
    assert row[2] != "senhaSegura123" and "$" in row[2]


def test_leitura_senha_usa_input_compativel_com_colagem_no_terminal(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt="": "SenhaColada123")
    from configurar import ler_senha
    assert ler_senha("Senha: ") == "SenhaColada123"


def test_preparar_migra_esquema_5_com_backup_e_preserva_dados(monkeypatch, tmp_path):
    from pathlib import Path
    raiz = Path(__file__).resolve().parents[1]
    banco = tmp_path / "livro-v5.db"
    monkeypatch.setenv("LIVRO_DB", str(banco))
    c = sqlite3.connect(banco)
    c.executescript((raiz / "livro" / "001_inicial.sql").read_text(encoding="utf-8"))
    for nome in ("002_setores.sql", "003_financeiro.sql", "004_integracao.sql"):
        for comando in (raiz / "livro" / nome).read_text(encoding="utf-8").split(";\n"):
            if comando.strip(): c.execute(comando)
    c.execute("ALTER TABLE registro RENAME TO registro_legado")
    for comando in (raiz / "livro" / "005_anexos.sql").read_text(encoding="utf-8").split(";\n"):
        if comando.strip(): c.execute(comando)
    c.execute("INSERT INTO usuario(nome,senha,perfil) VALUES(?,?,?)", ("admin", "hash-de-teste", "Administrador"))
    c.execute("INSERT INTO rebanho_eventos(id,data,animal,ocorrencia,meta_versao,meta_criado_por,meta_criado_em) VALUES(?,?,?,?,?,?,?)", ("evt-1", "2026-12-01", "Vaca 1", "Observação antiga", 1, "admin", 1.0))
    c.commit(); c.close()
    preparar()
    with sqlite3.connect(banco) as c:
        assert c.execute("PRAGMA user_version").fetchone()[0] == 6
        assert c.execute("SELECT ocorrencia FROM rebanho_eventos WHERE id='evt-1'").fetchone()[0] == "Observação antiga"
        assert c.execute("SELECT tipo_de_ocorrencia FROM rebanho_eventos WHERE id='evt-1'").fetchone()[0] is None
        assert {r[1] for r in c.execute("PRAGMA table_info(agro_produtividade)")} >= {"data_de_referencia"}
        assert {r[1] for r in c.execute("PRAGMA table_info(func_jornada)")} >= {"horas_extras_h"}
    assert list(tmp_path.glob("livro-v5-antes-migracao-*.db"))
