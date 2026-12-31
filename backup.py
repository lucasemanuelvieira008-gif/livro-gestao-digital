"""Backup completo e restauração segura do Livro de Gestão Digital.

Uso:
  python backup.py criar
  python backup.py restaurar ARQUIVO.zip

O ZIP contém o banco SQLite e todos os anexos. Pare o servidor antes de restaurar.
"""
import os
import shutil
import sqlite3
import sys
import tempfile
import time
import uuid
import zipfile
from pathlib import Path, PurePosixPath

from livro.app import caminho, RAIZ

VERSAO_ESQUEMA = 6
TABELAS_OBRIGATORIAS = {"usuario", "sessao", "auditoria", "leite_dia", "caixa_entradas", "caixa_saidas", "anexos"}


def validar_banco(arquivo, exigir_versao=True, aceitar_legado=False):
    arquivo = Path(arquivo)
    if not arquivo.is_file() or arquivo.stat().st_size == 0:
        raise ValueError("Arquivo de banco inexistente ou vazio.")
    con = sqlite3.connect(f"file:{arquivo.resolve()}?mode=ro", uri=True)
    try:
        integridade = con.execute("PRAGMA integrity_check").fetchone()[0]
        if integridade != "ok":
            raise ValueError(f"Banco reprovado na verificação de integridade: {integridade}")
        versao = con.execute("PRAGMA user_version").fetchone()[0]
        permitidas = (1, 3, 4, 5, VERSAO_ESQUEMA) if aceitar_legado else (VERSAO_ESQUEMA,)
        if exigir_versao and versao not in permitidas:
            raise ValueError(f"Versão de banco incompatível: {versao}. Permitidas: {permitidas}.")
        if versao == VERSAO_ESQUEMA:
            tabelas = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            faltantes = TABELAS_OBRIGATORIAS - tabelas
            if faltantes:
                raise ValueError("Banco incompleto. Tabelas ausentes: " + ", ".join(sorted(faltantes)))
            if con.execute("SELECT COUNT(*) FROM usuario").fetchone()[0] < 1:
                raise ValueError("Banco sem usuário cadastrado; restauração recusada.")
    finally:
        con.close()
    return True


def copiar(origem, destino):
    origem, destino = Path(origem), Path(destino)
    if origem.resolve() == destino.resolve():
        raise ValueError("Origem e destino do backup não podem ser o mesmo arquivo.")
    validar_banco(origem, aceitar_legado=True)
    destino.parent.mkdir(parents=True, exist_ok=True)
    fd, temporario = tempfile.mkstemp(prefix=destino.name + ".", suffix=".tmp", dir=destino.parent)
    os.close(fd)
    try:
        with sqlite3.connect(f"file:{origem.resolve()}?mode=ro", uri=True) as a:
            with sqlite3.connect(temporario) as b:
                a.backup(b)
                resultado = b.execute("PRAGMA integrity_check").fetchone()[0]
                if resultado != "ok":
                    raise ValueError("A cópia de segurança não passou na verificação de integridade.")
        validar_banco(temporario, aceitar_legado=True)
        os.replace(temporario, destino)
    finally:
        if os.path.exists(temporario):
            os.remove(temporario)
    return destino


def pasta_backups():
    return Path(os.environ.get("LIVRO_BACKUP_DIR", RAIZ / "backups"))


def criar():
    atual = caminho()
    validar_banco(atual)
    pasta = pasta_backups()
    pasta.mkdir(exist_ok=True)
    base = time.strftime("livro-%Y%m%d-%H%M%S")
    destino = pasta / f"{base}.zip"
    sufixo = 0
    while destino.exists():
        sufixo += 1; destino = pasta / f"{base}-{sufixo}.zip"
    with tempfile.TemporaryDirectory(prefix="livro-backup-") as temp:
        temporario = Path(temp)
        banco_tmp = copiar(atual, temporario / "livro.db")
        anexos = atual.parent / "anexos"
        with zipfile.ZipFile(destino, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            z.write(banco_tmp, "livro.db")
            if anexos.is_dir():
                for f in anexos.rglob("*"):
                    if f.is_file(): z.write(f, "anexos/" + f.relative_to(anexos).as_posix())
    return destino


def _validar_zip(z):
    nomes = z.namelist()
    if "livro.db" not in nomes:
        raise ValueError("Backup ZIP não contém livro.db.")
    total = 0
    for info in z.infolist():
        p = PurePosixPath(info.filename)
        if "\\" in info.filename or ":" in info.filename or p.is_absolute() or ".." in p.parts or not (info.filename == "livro.db" or info.filename.startswith("anexos/")):
            raise ValueError("O backup contém um caminho não permitido.")
        if (info.external_attr >> 16) & 0o170000 == 0o120000:
            raise ValueError("O backup contém link simbólico não permitido.")
        total += info.file_size
        if total > 1024 * 1024 * 1024:
            raise ValueError("Backup excede o limite de 1 GB.")
    return nomes


def restaurar(origem):
    origem, destino = Path(origem), caminho()
    if origem.suffix.lower() == ".zip":
        with tempfile.TemporaryDirectory(prefix="livro-restaurar-") as temp:
            temp = Path(temp)
            with zipfile.ZipFile(origem, "r") as z:
                _validar_zip(z); z.extractall(temp)
            banco_novo = temp / "livro.db"
            validar_banco(banco_novo)
            backup_atual = criar() if destino.exists() else None
            copiar(banco_novo, destino)
            anexos_novos = temp / "anexos"
            atual = destino.parent / "anexos"
            stage = destino.parent / ("anexos-novo-" + uuid.uuid4().hex)
            antigo = destino.parent / ("anexos-antigo-" + uuid.uuid4().hex)
            try:
                if anexos_novos.exists(): shutil.copytree(anexos_novos, stage)
                else: stage.mkdir()
                if atual.exists(): os.replace(atual, antigo)
                os.replace(stage, atual)
                if antigo.exists(): shutil.rmtree(antigo)
            except Exception:
                if atual.exists() and antigo.exists(): shutil.rmtree(atual, ignore_errors=True)
                if antigo.exists(): os.replace(antigo, atual)
                shutil.rmtree(stage, ignore_errors=True)
                raise
            if backup_atual: print(f"Backup do banco e anexos atuais: {backup_atual}")
    else:
        validar_banco(origem)
        con = sqlite3.connect(origem)
        try: qtd = con.execute("SELECT COUNT(*) FROM anexos").fetchone()[0]
        finally: con.close()
        if qtd:
            raise ValueError("Este banco possui anexos. Restaure o backup ZIP completo para não perder arquivos.")
        backup_atual = criar() if destino.exists() else None
        copiar(origem, destino)
        if backup_atual: print(f"Backup do banco e anexos atuais: {backup_atual}")
    validar_banco(destino)
    return destino


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("criar", "restaurar"):
        sys.exit("Uso: python backup.py criar | restaurar ARQUIVO.zip")
    try:
        if sys.argv[1] == "criar":
            print("Backup completo criado e validado:", criar())
        else:
            if len(sys.argv) != 3: sys.exit("Informe o caminho do arquivo .zip para restaurar.")
            print("Restauração concluída e validada:", restaurar(sys.argv[2]))
    except (OSError, sqlite3.Error, ValueError, zipfile.BadZipFile) as exc:
        sys.exit(f"ERRO: {exc}")
