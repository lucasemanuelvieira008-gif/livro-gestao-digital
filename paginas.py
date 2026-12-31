"""Campos das 12 páginas. 'Rótulo:tipo*' — t texto, l longo, d data, h hora, n número, i inteiro,
m dinheiro, M dinheiro com sinal, a|b opções; * obrigatório."""
import re, unicodedata
ATIV = "Pecuária leiteira|Agricultura|Criação de animais|Manutenção e infraestrutura|Administrativo e outros"
FORMA = "Dinheiro|Pix|Transferência|Cartão|À prazo|Outros"
def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")
def S(key, title, spec):
    fields = []
    for part in spec.split(";"):
        label, typ = part.strip().rsplit(":", 1)
        req = typ.endswith("*"); typ = typ.rstrip("*")
        f = {"key": slug(label), "label": label, "type": typ, "required": req}
        if "|" in typ: f.update(type="s", options=typ.split("|"))
        fields.append(f)
    return {"key": key, "title": title, "fields": fields}
EVENTOS = S("rebanho.eventos", "Saúde, reprodução e ocorrências", "Data:d*;Animal:t*;Tipo de ocorrência:Mastite|Parto|Aborto|Morte|Doença|Acidente|Outro*;Ocorrência:t*;Tratamento/observações:l;Próxima data:d;Responsável:t")
def P(n, title, icon, *sections): return {"n": n, "title": title, "icon": icon, "sections": list(sections)}
PAGINAS = [
P(1, "Cadastro e planejamento", "🏡",
  S("cadastro.fazenda","Identificação da propriedade","Nome da fazenda:t*;Proprietário/responsável:t;Município/UF:t;Área total (ha):n;Atividade principal:t;Atividades complementares:t;Contato:t;Ano de início:i;Localização/referência:t;Número de funcionários:i"),
  S("cadastro.metas","Objetivos e metas","Objetivo:t*;Indicador de acompanhamento:t;Meta:t;Prazo:d"),
  S("cadastro.acoes","Plano de ação","Ação/projeto:t*;Responsável:t;Prazo:d;Status:Pendente|Em andamento|Concluído"),
  S("cadastro.notas","Anotações gerais","Anotação:l*")),
P(2, "Produção diária de leite", "🐄",
  S("leite.dia","Registro diário da produção","Data:d*;Vacas em lactação:i*;Vacas secas:i;Novilhas:i;Bezerras:i;Bezerros:i;Touros:i;Outros animais:i;Manhã (L):n;Tarde (L):n;Venda (L):n;Consumo próprio (L):n;Outros usos (L):n;Leite descartado (L):n;Preço (R$/L):m;Observações:l"),
  S("leite.racao","Consumo de ração e suplementos","Data:d*;Tipo de ração/suplemento:t*;Quantidade:n;Unidade:kg|saco;Custo (R$):m"),
  S("leite.qualidade","Qualidade do leite","Data:d*;Gordura (%):n;Proteína (%):n;CCS (células/mL):i;CBT (UFC/mL):i;Observações:l"),
  EVENTOS,
  S("leite.notas","Observações e planejamento","Data:d*;Anotação:l*")),
P(3, "Produção agrícola", "🌱",
  S("agro.plano","Planejamento das culturas","Cultura:t*;Área (ha):n;Data plantio:d;Previsão colheita:d;Responsável:t"),
  S("agro.operacoes","Insumos e operações","Data:d*;Cultura/área:t*;Etapa:t;Operação ou insumo:t*;Quantidade:n;Custo (R$):m;Observações:l"),
  S("agro.colheita","Colheita e armazenamento","Data:d*;Cultura:t*;Quantidade colhida:n;Unidade:t;Destino/local:t"),
  S("agro.produtividade","Produção e produtividade","Data de referência:d*;Cultura:t*;Área (ha):n*;Produção total:n*;Unidade:t*;Custo total (R$):m;Receita (R$):m;Destino/observações:l"),
  S("agro.notas","Observações, perdas e próximos trabalhos","Data:d*;Anotação:l*")),
P(4, "Livro-caixa", "💰",
  S("caixa.abertura","Saldo anterior ao primeiro lançamento","Saldo inicial (R$):M*"),
  S("caixa.entradas","Entradas (receitas)","Data:d*;Descrição:t*;Origem:Leite|Agricultura|Outros*;Valor (R$):m*;Forma de recebimento:"+FORMA+";Comprovante:t;Observações:l"),
  S("caixa.saidas","Saídas (despesas)","Data:d*;Descrição:t*;Categoria:t*;Atividade:"+ATIV+"*;Valor (R$):m*;Forma de pagamento:"+FORMA+";Comprovante:t;Observações:l"),
  S("caixa.notas","Observações e anotações importantes","Data:d*;Anotação:l*")),
P(5, "Contas a pagar e a receber", "🧾",
  S("contas.receber","Contas a receber","Data da venda:d;Descrição:t*;Cliente/comprador:t*;Origem:t;Valor (R$):m*;Data prevista de recebimento:d*;Data recebida:d;Situação:Pendente|Parcial|Recebido*;Observações:l"),
  S("contas.pagar","Contas a pagar","Data da compra:d;Descrição:t*;Fornecedor/prestador:t*;Categoria:t;Atividade:"+ATIV+"*;Valor (R$):m*;Data de vencimento:d*;Data de pagamento:d;Situação:Pendente|Parcial|Pago*;Observações:l"),
  S("contas.acordos","Pendências e acordos","Data:d*;Pessoa/empresa:t*;Descrição do acordo:l;Valor (R$):m;Próxima ação:t;Prazo:d"),
  S("contas.notas","Observações","Data:d*;Anotação:l*")),
P(6, "Funcionários e salários", "👥",
  S("func.cadastro","Cadastro dos funcionários","Nome:t*;Função:t;Data de admissão:d;Tipo de contrato:Fixo|Diária|Outro;Salário/diária (R$):m;Telefone:t;Jornada/escala:t;Observações:l"),
  S("func.jornada","Jornada e atividades","Data:d*;Funcionário:t*;Horário de entrada:h;Horário de saída:h;Horas extras (h):n;Atividades realizadas:l;Observações:l"),
  S("func.obrigacoes","Salários a pagar (por competência)","Data de vencimento:d*;Competência:t*;Funcionário:t*;Atividade:"+ATIV+"*;Salário/diária (R$):m*;Adicionais (R$):m;Descontos (R$):m;Observações:l"),
  S("func.salarios","Registros anteriores de pagamento (sem efeito no caixa)","Data do pagamento:d*;Mês de referência:t*;Funcionário:t*;Salário/diária (R$):m*;Adicionais (R$):m;Descontos (R$):m;Adiantamentos (R$):m;Observações:l"),
  S("func.adiantamentos","Adiantamentos e outros pagamentos","Data:d*;Funcionário:t*;Descrição:t;Valor (R$):m*;Forma de pagamento:"+FORMA+";Observações:l;Competência:t*;Atividade:"+ATIV+"*"),
  S("func.ocorrencias","Férias, faltas e ocorrências","Data:d*;Funcionário:t*;Tipo:Falta|Atestado|Férias|Advertência|Outro;Descrição/motivo:l;Providência:t;Responsável:t;Observações:l"),
  S("func.notas","Observações e comprovantes","Data:d*;Anotação:l*")),
P(7, "Estoque e insumos", "📦",
  S("estoque.mov","Entradas e saídas","Data:d*;Insumo:t*;Entrada:n;Saída/uso:n;Unidade:t*;Custo unit. (R$):m;Fornecedor/observações:t"),
  S("estoque.conferencia","Conferência de estoque","Data:d*;Insumo:t*;Contagem real:n;Unidade:t;Estoque mínimo:n;Ação necessária:t;Responsável:t"),
  S("estoque.compras","Compras previstas","Insumo:t*;Quantidade necessária:n;Unidade:t;Preço estimado (R$):m;Fornecedor:t;Prioridade:Alta|Média|Baixa;Data prevista:d;Observações:l")),
P(8, "Manutenção de máquinas", "🚜",
  S("maq.cadastro","Cadastro de máquinas","Nome da máquina:t*;Tipo:t*;Identificação:t"),
  S("maq.manutencoes","Controle de manutenção","Data:d*;Máquina/equipamento:t*;Problema/serviço:t*;Peças/insumos:t;Custo (R$):m;Responsável:t"),
  S("maq.preventiva","Manutenção preventiva","Equipamento:t*;Última revisão:d;Próxima revisão:d;Verificação:t;Status:t;Responsável:t"),
  S("maq.paradas","Paradas, riscos e observações","Data:d*;Equipamento:t*;Tempo parado (h):n;Risco/impacto:t;Ação tomada:t;Observações:l")),
P(9, "Compradores, entregas e vendas", "🚚",
  S("vendas.compradores","Cadastro de compradores","Comprador:t*;Produto:t;Contato:t;Cidade/localidade:t;Preço/condição:t;Prazo:t;Forma de pagamento:t;Observações:l"),
  S("vendas.entregas","Entregas e vendas","Data:d*;Comprador:t*;Produto:t*;Quantidade:n*;Preço unit. (R$):m*;Condição de venda:À vista|A prazo*;Vencimento:d;Forma de pagamento:t;Observações:l"),
  S("vendas.recebimentos","Recebimentos e pendências","Data prevista:d*;Comprador:t*;Produto/origem:t;Valor (R$):m*;Recebido?:Não|Parcial|Sim*;Data recebida:d;Observações:l"),
  S("vendas.negociacoes","Negociações e novos clientes","Data:d*;Anotação:l*")),
P(10, "Cadastro e controle do rebanho", "🐮",
  S("rebanho.animais","Cadastro do rebanho","ID/brinco:t*;Nome:t;Categoria:Vaca em lactação|Vaca seca|Novilha|Bezerra|Bezerro|Touro|Outros*;Nascimento:d;Situação:t;Observações:l"),
  EVENTOS,
  S("rebanho.reproducao","Reprodução, partos e secagem","Animal:t*;Cobertura/IA:d;Previsão parto:d;Parto/secagem:d;Status:Inseminada|Prenha|Vazia|Parida|Seca|Perdida|Outro;Observações:l"),
  S("rebanho.veterinario","Acompanhamento veterinário","Data:d*;Anotação:l*")),
P(11, "Resumo financeiro mensal", "📊",
  S("resumo.investimentos","Investimentos do mês","Data:d*;Descrição:t*;Atividade:"+ATIV+"*;Valor (R$):m*;Forma de pagamento:"+FORMA+";Observações:l"),
  S("resumo.producao","Produção e vendas do mês","Data:d*;Item:Leite (litros)|Animais (unidade)|Milho (sacas/ton)|Feijão (sacas/ton)|Outros produtos*;Quantidade:n;Valor (R$):m"),
  S("resumo.notas","Observações, decisões e próximo mês","Data:d*;Anotação:l*")),
P(12, "Indicadores e avaliação mensal", "🎯",
  S("ind.manual","Indicadores (preenchimento manual)","Data:d*;Grupo:Produção leiteira|Rebanho e saúde|Agricultura|Estoque|Custos|Pessoas|Manutenção|Comercial|Financeiro*;Indicador:t*;Resultado:t;Meta:t;Observações:l"),
  S("ind.avaliacao","Avaliação geral do mês","Data:d*;Pontos positivos:l;Pontos a melhorar:l;Ações e metas para o próximo mês:l"),
  S("ind.plano","Plano de ação","O que fazer:t*;Responsável:t;Prazo:d;Status:Pendente|Em andamento|Concluído;Problema/oportunidade:t;Causa provável:t;Observações:l")),
]
SECOES = {s["key"]: s for p in PAGINAS for s in p["sections"]}
