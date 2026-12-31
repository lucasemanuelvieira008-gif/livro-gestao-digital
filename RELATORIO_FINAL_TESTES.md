# Relatório de testes — candidata 1.0.0-rc1

## Resultado automatizado
- **37 testes aprovados** na suíte completa.
- Testes de CRUD nas 49 seções únicas distribuídas nas 12 páginas.
- Cálculos de leite, folha, caixa, contas, baixas, vendas, investimentos e estoque.
- Migrações dos esquemas 1, 3 e 4 para o esquema 5.
- Backup e restauração ZIP com anexos.
- Exportação XLSX/PDF e autenticação.
- Permissões, CSRF, limite de sessões e bloqueio de tentativas de login.
- Upload, validação, download, exclusão e auditoria de anexos.
- Gestão de usuários e proteção do último Administrador.
- Certificados locais e configuração HTTPS.

## Verificações complementares
- `python -m compileall -q .`: aprovado.
- `node --check` no JavaScript principal: aprovado.
- Emulação móvel Chromium em 320, 375, 390 e 430 px: sem overflow horizontal.
- Handshake HTTPS local com certificado assinado pela CA local: resposta HTTP 200.
- ZIP extraído em diretório limpo: 37 testes aprovados e banco novo criado no esquema 5.

## Não homologado nesta sessão
- Execução dos arquivos BAT em Windows físico.
- Migração de uma base de produção real do usuário.
- Instalação e confiança do certificado no iPhone físico.
- Teste Safari/iOS real, inclusive instalação na Tela de Início.

**Conclusão:** candidata de release pronta para homologação do usuário; não declarar versão final de produção até completar o checklist físico.
