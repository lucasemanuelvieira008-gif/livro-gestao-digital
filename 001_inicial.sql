CREATE TABLE usuario(id INTEGER PRIMARY KEY, nome TEXT UNIQUE NOT NULL, senha TEXT NOT NULL, perfil TEXT NOT NULL);
CREATE TABLE sessao(token TEXT PRIMARY KEY, usuario_id INTEGER NOT NULL, csrf TEXT NOT NULL, visto REAL NOT NULL);
CREATE TABLE registro(id TEXT PRIMARY KEY, farm_id INTEGER NOT NULL DEFAULT 1, secao TEXT NOT NULL, dados TEXT NOT NULL,
  external_id TEXT UNIQUE, origem TEXT NOT NULL DEFAULT 'manual', revisao TEXT NOT NULL DEFAULT 'conferido',
  sync_status TEXT NOT NULL DEFAULT 'local', versao INTEGER NOT NULL DEFAULT 1, criado_por TEXT, criado_em REAL, excluido_em REAL);
CREATE INDEX ix_registro ON registro(secao, excluido_em);
CREATE TABLE auditoria(id INTEGER PRIMARY KEY, usuario TEXT, acao TEXT, registro_id TEXT, antes TEXT, depois TEXT, em REAL);
CREATE TABLE sync_historico(id INTEGER PRIMARY KEY, registro_id TEXT, resultado TEXT, em REAL);
PRAGMA user_version=1;
