# Atualização — fluxo de cadastro inspirado no Leitor Gestor

## Alteração
O cadastro das seções do Livro de Gestão Digital passou a usar um formulário modal padronizado, seguindo o fluxo operacional do Leitor Gestor: adicionar, preencher campos, salvar, visualizar na listagem e editar.

## Comportamento
- O botão `+ Adicionar informação` abre o formulário da seção selecionada.
- Os campos são gerados a partir da definição daquela seção, respeitando obrigatoriedade, opções, datas, horas, números, valores monetários e textos longos.
- `Salvar informação` envia os dados à API existente e grava no SQLite.
- Após a confirmação do servidor, o formulário fecha e a seção é atualizada.
- `Editar` usa o mesmo formulário, preenchido com os dados existentes.
- Erros de validação são exibidos sem descartar o formulário preenchido.
- O layout é responsivo e mantém o padrão verde/creme do Livro.

## Testes
- CRUD automatizado em todas as seções das 12 páginas.
- Teste de interface para presença do fluxo modal, handlers de adicionar/salvar/editar e atualização após salvar.
- Verificação sintática do JavaScript com Node.js.

A automação de navegador visual não foi executada neste ambiente; a validação final no Windows do usuário continua necessária.
