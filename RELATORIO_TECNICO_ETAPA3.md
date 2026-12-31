# Relatório técnico: etapa 3

## Fluxos
- Venda → conta a receber (vínculo único) → baixa → caixa. À vista: a baixa é imediata.
- Obrigação salarial (funcionário + competência, única) → conta a pagar → baixa → saída.
- Adiantamento → saída no caixa; reduz o valor a pagar da competência.
- Registros gerados não são editados diretamente. Estornar baixa ou excluir adiantamento exige Administrador.

## Regras
- Receita: contas a receber pela data da venda + entradas diretas do caixa.
- Despesa operacional: contas a pagar pela data da compra + salário bruto (salário + adicionais − descontos) na competência + saídas diretas.
- Investimentos: somente o quadro Investimentos; categoria "investimento" em caixa/contas fica fora das despesas e gera aviso.
- Fluxo de caixa: somente o livro-caixa. Investimento pago precisa ser lançado no caixa.
- Sem dado, o indicador fica "Indisponível"; dado parcial fica "Incompleto".

## Limitações
- O quadro "Recebimentos e pendências" da página 9 continua só informativo, sem efeito no caixa.
- Vendas, adiantamentos e pagamentos anteriores não são integrados automaticamente.
- Lançamento manual e conta para o mesmo fato podem contar duas vezes; há alerta apenas em data e valor iguais (baixa) ou venda igual.
- Adiantamento sem obrigação na competência aparece no caixa, mas não na despesa até a obrigação ser registrada.
- Mastite e partos são contados por palavra nos eventos. Receita na margem usa o preço do registro diário de leite.
- Totais da página 9 e da página 2 não alimentam a receita: só vendas integradas, contas e caixa.

## Campos novos
Condição de venda e vencimento (vendas); competência e atividade (adiantamentos); quadro "Salários a pagar".

## Ensaio de migração 3 → 4 (dados sintéticos gravados pelo código da etapa 2)
- Integridade: ok; login com a senha anterior: 200; consultas das páginas 9, 11 e 12: [200, 200, 200, 200]
- Linhas conferidas sem alteração: usuários 1, auditorias 49, sessões 1, tabelas 55
- Backup automático antes da migração; falha desfaz a transação.

Atualização: pare o servidor, copie `dados`, rode `python -m livro.migrar`. Também migra direto da etapa 1.
Recuperação: `python backup.py restaurar ARQUIVO-antes-migracao.db` e voltar ao código da versão correspondente.
