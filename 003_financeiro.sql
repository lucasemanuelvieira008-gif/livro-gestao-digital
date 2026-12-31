CREATE TABLE baixa(
 id TEXT PRIMARY KEY, titulo_secao TEXT NOT NULL CHECK(titulo_secao IN ('contas.receber','contas.pagar')), titulo_id TEXT NOT NULL,
 data TEXT NOT NULL CHECK(data IS date(data)), valor INTEGER NOT NULL CHECK(valor>0), forma TEXT NOT NULL,
 caixa_secao TEXT NOT NULL, caixa_id TEXT NOT NULL UNIQUE, criado_por TEXT NOT NULL, criado_em REAL NOT NULL,
 estornada_em REAL, estornada_por TEXT);
CREATE INDEX ix_baixa ON baixa(titulo_id);
PRAGMA user_version=3;
