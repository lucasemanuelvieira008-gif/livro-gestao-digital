# Prioridade 3 — Cálculos, financeiro e indicadores

**Status: implementada e testada em ambiente automatizado.**

## Revisões e correções
- Revisados os cálculos de produção diária/mensal, média diária, média por vaca, preço médio ponderado e receita bruta.
- Confirmada a separação entre resultado por competência e movimentação efetiva do caixa.
- Confirmada a regra de folha: salário líquido a pagar considera salário + adicionais − descontos − adiantamentos; a despesa de mão de obra por competência considera salário + adicionais − descontos, sem somar o adiantamento novamente como despesa. O adiantamento é saída de caixa e abatimento do valor a pagar.
- Estoque mínimo agora é comparado por insumo **e unidade**, evitando somar kg com sacas ou outras unidades diferentes.
- Resumo financeiro tolera lançamentos antigos de caixa sem atividade informada, classificando-os como "Sem atividade" em vez de falhar.
- Mantidos estados explícitos para indicadores: calculado, incompleto, manual ou indisponível; não se inventam resultados quando faltam dados.

## Testes executados
- `python -m pytest -q`: **24 passed**.
- Cobertura inclui produção e preço ponderado, folha e adiantamentos, caixa, contas e baixas, investimentos, comparativo, indicadores e estoque por unidade.

## Indicadores que permanecem indisponíveis ou incompletos por falta de dados estruturados
- Taxa de prenhez e mortalidade do rebanho.
- Horas extras.
- Produtividade agrícola mensal, pois o cadastro atual de produtividade não possui data de referência.
- Alguns indicadores de saúde são estimados por busca de palavras em ocorrências; permanecem marcados como incompletos.
- Indicadores de estoque dependem de contagem e estoque mínimo preenchidos.

Esses estados são intencionais: não devem ser apresentados como cálculos confiáveis enquanto o modelo de dados não suportar a informação necessária.
