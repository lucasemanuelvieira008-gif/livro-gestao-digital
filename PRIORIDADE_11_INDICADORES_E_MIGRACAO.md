# Prioridade 11 — Indicadores estruturados e migração de banco

**Versão:** 1.0.3-rc1  
**Status:** candidata a homologação; não é declaração de versão final.

## Implementação

- Produtividade agrícola recebe `data_de_referencia`; cálculo: produção total dividida pela área, considerando os registros do mês e apresentando o resultado por unidade. Unidades diferentes não devem ser somadas entre si.
- Eventos do rebanho recebem `tipo_de_ocorrencia` com classificação estruturada (Mastite, Parto, Aborto, Morte, Doença, Acidente ou Outro). Os indicadores de mastite, partos e mortalidade usam essa classificação.
- Reprodução utiliza os estados Prenha e Vazia nos diagnósticos vinculados ao mês de cobertura/IA. Fórmula: Prenha ÷ (Prenha + Vazia) × 100.
- Jornada recebe `horas_extras_h`; o indicador soma os valores informados no mês.

## Migração SQLite 5 → 6

O script `livro/006_indicadores.sql` adiciona três colunas opcionais com `ALTER TABLE ... ADD COLUMN`. Não remove nem reescreve colunas e registros existentes. Valores históricos dos novos campos permanecem `NULL`, pois não são inferidos a partir de texto livre. A migração cria cópia de segurança, executa em transação e valida `integrity_check` e `foreign_key_check`. A inicialização de banco novo também aplica a migração 006.

## Limitações dos indicadores

- Taxa de prenhez é uma proporção dos diagnósticos Prenha/Vazia registrados no mês de cobertura/IA; não representa taxa de concepção por inseminação com protocolo reprodutivo completo.
- Produtividade é calculada por unidade e área. Não misturar sacas, kg ou outras unidades.
- Eventos históricos sem classificação estruturada não são classificados automaticamente, mesmo que o texto livre mencione mastite, parto ou morte.
- Horas extras e data de referência da produtividade não são reconstruídas para registros antigos; devem ser preenchidas nos novos lançamentos ou corrigidas manualmente quando houver fonte confiável.
- Mortalidade é contagem absoluta de eventos classificados como Morte, não taxa percentual. Para taxa seria necessário definir população exposta/média no período.

## Verificações automatizadas

- `pytest -q`: 49 testes aprovados.
- `python -m compileall -q livro`: aprovado.
- Homologação em Windows e iPhone reais permanece pendente e deve ser executada pelo usuário no ambiente de instalação.
