ALTER TABLE vendas_entregas ADD COLUMN "condicao_de_venda" TEXT CHECK("condicao_de_venda" IN ('À vista','A prazo'));
ALTER TABLE vendas_entregas ADD COLUMN "vencimento" TEXT CHECK("vencimento" IS date("vencimento"));
ALTER TABLE func_adiantamentos ADD COLUMN "competencia" TEXT;
ALTER TABLE func_adiantamentos ADD COLUMN "atividade" TEXT;
CREATE TABLE func_obrigacoes(
 id TEXT PRIMARY KEY, "data_de_vencimento" TEXT NOT NULL CHECK("data_de_vencimento" IS date("data_de_vencimento")),
 "competencia" TEXT NOT NULL, "funcionario" TEXT NOT NULL, "atividade" TEXT NOT NULL, "salario_diaria_r" INTEGER NOT NULL,
 "adicionais_r" INTEGER, "descontos_r" INTEGER, "observacoes" TEXT,
 meta_farm_id INTEGER NOT NULL DEFAULT 1 REFERENCES fazenda_conta(id), meta_external_id TEXT UNIQUE, meta_origem TEXT NOT NULL DEFAULT 'manual',
 meta_revisao TEXT NOT NULL DEFAULT 'conferido', meta_sync_status TEXT NOT NULL DEFAULT 'local', meta_versao INTEGER NOT NULL DEFAULT 1,
 meta_criado_por TEXT, meta_criado_em REAL, meta_excluido_em REAL);
CREATE UNIQUE INDEX ux_obrigacao ON func_obrigacoes(lower(trim("funcionario")),"competencia") WHERE meta_excluido_em IS NULL;
CREATE TABLE vinculo(origem_secao TEXT NOT NULL, origem_id TEXT PRIMARY KEY, destino_secao TEXT NOT NULL, destino_id TEXT NOT NULL UNIQUE);
PRAGMA user_version=4;
