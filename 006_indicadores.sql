ALTER TABLE rebanho_eventos ADD COLUMN tipo_de_ocorrencia TEXT;
ALTER TABLE agro_produtividade ADD COLUMN data_de_referencia TEXT;
ALTER TABLE func_jornada ADD COLUMN horas_extras_h TEXT;
PRAGMA user_version=6;
