# Checklist de homologação final — versão candidata 1.0

A aprovação automatizada não substitui a conferência da instalação real. Marque cada item somente depois de executar no computador/dispositivo que será usado na fazenda.

## Windows — instalação limpa
- [ ] Python 3.10+ instalado.
- [ ] Extração do ZIP em uma pasta local.
- [ ] `INICIAR.bat` cria `.venv`, instala dependências e abre a aplicação.
- [ ] Primeiro Administrador é criado e consegue entrar.
- [ ] Fechar/reabrir o sistema preserva os dados.

## Migração — instalação existente
- [ ] Fazer cópia externa da pasta `dados` da instalação anterior.
- [ ] Parar o servidor antigo.
- [ ] Atualizar os arquivos de código sem apagar `dados`.
- [ ] `INICIAR.bat` migra o banco e cria backup anterior à migração.
- [ ] Usuários, registros, lançamentos, sessões/auditoria preservados conforme a migração.
- [ ] Login com a senha anterior funciona.

## Operação
- [ ] Criar, editar, pesquisar e excluir um registro de teste em cada página.
- [ ] Conferir produção diária, total de vacas e total do rebanho.
- [ ] Conferir contas a pagar/receber, baixa parcial, baixa total e estorno.
- [ ] Conferir venda à vista e a prazo.
- [ ] Conferir salário, adiantamento e valor líquido a pagar.
- [ ] Conferir estoque com unidades diferentes.
- [ ] Criar anexo PDF e foto, baixar e excluir.
- [ ] Abrir histórico de alterações.
- [ ] Criar usuário Operador e Consulta; testar permissões.
- [ ] Exportar CSV, XLSX e PDF; conferir os arquivos.
- [ ] Criar backup ZIP e restaurar em cópia de teste.

## iPhone — Safari real
- [ ] Instalar `certificados/ca.crt` e habilitar confiança total.
- [ ] Abrir `https://IP_DO_COMPUTADOR:8000` na mesma rede Wi-Fi.
- [ ] Login e navegação pelas 12 páginas.
- [ ] Criar e editar registro.
- [ ] Anexar e baixar arquivo.
- [ ] Baixar XLSX e PDF.
- [ ] Adicionar à Tela de Início e reabrir.
- [ ] Verificar orientação vertical/horizontal e teclado nos formulários.

## Critério de aceite
A versão só será considerada final após os itens críticos de Windows, migração, backup/restauração e Safari real serem aprovados e qualquer falha encontrada ser corrigida e retestada.
