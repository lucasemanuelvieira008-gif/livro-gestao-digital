# Compilação iOS sem Mac local

O projeto inclui `.github/workflows/ios-build.yml`. O GitHub Actions executa o Xcode em runner macOS hospedado e valida a compilação para simulador, sem assinatura.

**Isso não instala o aplicativo no iPhone e não produz IPA assinado.** Para instalação física, será necessário serviço de build macOS com assinatura Apple (ou acesso temporário a um Mac). Para TestFlight/App Store, será necessária conta Apple Developer e configuração no App Store Connect.

Não envie arquivos `.p12`, `.mobileprovision`, senhas, `ca.key` ou `servidor.key` para o GitHub.
