CREATE TABLE anexos (
  id TEXT PRIMARY KEY,
  secao TEXT NOT NULL,
  registro_id TEXT NOT NULL,
  nome_original TEXT NOT NULL,
  nome_armazenado TEXT NOT NULL UNIQUE,
  mime TEXT NOT NULL,
  tamanho INTEGER NOT NULL CHECK(tamanho > 0),
  enviado_por TEXT NOT NULL,
  enviado_em REAL NOT NULL
);
CREATE INDEX idx_anexos_registro ON anexos(secao, registro_id);
PRAGMA user_version=5;
