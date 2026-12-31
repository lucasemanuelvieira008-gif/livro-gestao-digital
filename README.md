# Livro de Gestão — aplicativo iOS 0.2.0 (base de homologação)

## O que foi preparado

- App SwiftUI com navegação nativa e configuração do endereço HTTPS do servidor Windows.
- Abre o Livro de Gestão existente em `WKWebView`, mantendo formulários, permissões, relatórios e regras no FastAPI.
- Sessão persistente do WebKit; aviso de falha de conexão; validação do endereço HTTPS/porta 8000.
- Navegação externa é encaminhada ao Safari; a aplicação interna permanece no host configurado.
- Compatível em configuração com iOS 16 ou superior, incluindo iOS 26. A compatibilidade real com iOS 26 ainda depende de execução em aparelho.
- Workflow GitHub Actions para compilar em simulador iOS usando runner macOS hospedado, sem exigir Mac local para a compilação de validação.

## Limitação importante

O workflow compila para o **iOS Simulator sem assinatura**. Isso não gera um IPA instalável no iPhone. Para instalar no iPhone físico é necessário assinar o app com uma identidade Apple e um provisioning profile, usando Xcode em Mac ou um serviço de build macOS na nuvem (por exemplo, Codemagic). A conta Apple Developer paga é necessária para TestFlight/App Store; a assinatura gratuita pode ser suficiente para testes pessoais via Xcode, sujeita às limitações da Apple.

## Arquitetura e requisitos

- App híbrido: interface e lógica continuam no FastAPI do computador Windows.
- Windows e iPhone devem estar na mesma rede Wi-Fi para conexão local.
- Inicie o servidor no Windows por `INICIAR_HTTPS.bat`.
- Instale no iPhone somente o certificado público `ca.crt` e habilite confiança total. Nunca copie `ca.key` ou `servidor.key` para o iPhone.
- Use o IPv4 do Windows, por exemplo `https://192.168.1.10:8000`.
- O computador precisa permanecer ligado. Ainda não existe modo offline para gravar novos registros nem sincronização em segundo plano.

## Build em nuvem sem Mac local

1. Crie um repositório privado no GitHub e envie o conteúdo deste pacote.
2. Abra a aba **Actions** e habilite os workflows.
3. Execute **iOS build validation** manualmente ou faça push de uma alteração em `ios/`.
4. O job usa runner macOS hospedado pelo GitHub, instala XcodeGen, gera o `.xcodeproj` e compila para simulador sem assinatura.
5. Para IPA assinado/TestFlight, configure posteriormente um serviço de assinatura/build macOS com certificado Apple Distribution e provisioning profile. Não coloque certificados ou senhas no repositório; use o cofre de secrets do serviço.

## Build manual em Mac

```bash
cd ios
brew install xcodegen
xcodegen generate
open LivroGestaoIOS.xcodeproj
```

No Xcode, configure Team e Bundle Identifier, conecte o iPhone e execute. Para TestFlight, archive e envie pelo Xcode/Transporter após configurar App Store Connect.

## Testes necessários no iPhone iOS 26

- Primeiro acesso e confiança do certificado CA.
- Conexão/reconexão quando o servidor Windows reiniciar.
- Login, logout e sessão após fechar/reabrir o app.
- Criação/edição/exclusão e anexos nas 12 páginas.
- Exportação e abertura de PDF/Excel.
- Teclado, rotação, safe areas, upload de fotos e navegação externa.

Nenhum desses testes físicos é declarado concluído nesta entrega.
