import SwiftUI
import WebKit
import UIKit

struct RootView: View {
    @AppStorage("livroServidorURL") private var servidorURL = ""
    @State private var editURL = ""
    @State private var configuracao = false
    @State private var erroConexao: String?

    var body: some View {
        NavigationStack {
            Group {
                if let url = urlConfigurada {
                    LivroWebView(url: url, erro: $erroConexao)
                        .ignoresSafeArea(edges: .bottom)
                        .overlay(alignment: .top) {
                            if let erroConexao {
                                HStack(spacing: 8) {
                                    Image(systemName: "wifi.exclamationmark")
                                    Text(erroConexao).font(.footnote)
                                    Spacer(minLength: 4)
                                    Button("Tentar novamente") { self.erroConexao = nil }
                                        .font(.footnote.weight(.semibold))
                                }
                                .padding(10)
                                .background(.regularMaterial)
                                .clipShape(RoundedRectangle(cornerRadius: 12))
                                .padding(.horizontal, 10)
                                .padding(.top, 6)
                            }
                        }
                } else {
                    telaInicial
                }
            }
            .navigationTitle("Livro de Gestão")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button { editURL = servidorURL; configuracao = true } label: {
                        Image(systemName: "gearshape")
                    }
                    .accessibilityLabel("Configurar servidor")
                }
            }
            .sheet(isPresented: $configuracao) { telaConfiguracao }
        }
        .tint(Color(red: 0.09, green: 0.29, blue: 0.20))
        .onAppear { editURL = servidorURL }
    }

    private var urlConfigurada: URL? {
        guard validar(servidorURL) else { return nil }
        return URL(string: servidorURL.trimmingCharacters(in: .whitespacesAndNewlines))
    }

    private var telaInicial: some View {
        VStack(spacing: 18) {
            Spacer()
            Image(systemName: "books.vertical.fill")
                .font(.system(size: 54))
                .foregroundStyle(Color(red: 0.09, green: 0.29, blue: 0.20))
            Text("Livro de Gestão Digital").font(.title2.bold())
            Text("Conecte este iPhone ao computador que executa o Livro de Gestão na mesma rede Wi-Fi.")
                .multilineTextAlignment(.center)
                .foregroundStyle(.secondary)
                .padding(.horizontal, 28)
            Button("Configurar conexão") { editURL = servidorURL; configuracao = true }
                .buttonStyle(.borderedProminent)
            Spacer()
            Text("A conexão utiliza HTTPS e o servidor local da fazenda.")
                .font(.caption).foregroundStyle(.secondary)
                .padding(.bottom, 18)
        }
    }

    private var telaConfiguracao: some View {
        NavigationStack {
            Form {
                Section("Servidor da fazenda") {
                    TextField("https://192.168.1.10:8000", text: $editURL)
                        .textInputAutocapitalization(.never)
                        .keyboardType(.URL)
                        .autocorrectionDisabled()
                        .textContentType(.URL)
                }
                Section("Antes de conectar") {
                    Label("iPhone e computador na mesma rede Wi-Fi", systemImage: "wifi")
                    Label("Servidor iniciado pelo INICIAR_HTTPS.bat", systemImage: "desktopcomputer")
                    Label("Certificado CA público confiável instalado no iPhone", systemImage: "checkmark.shield")
                    Text("No iPhone, instale somente ca.crt. Nunca compartilhe ca.key ou servidor.key. Depois, habilite a confiança em Ajustes > Geral > Sobre > Ajustes de Confiança de Certificados.")
                        .font(.footnote).foregroundStyle(.secondary)
                }
                Section {
                    Button("Salvar e conectar") {
                        servidorURL = editURL.trimmingCharacters(in: .whitespacesAndNewlines).trimmingCharacters(in: CharacterSet(charactersIn: "/"))
                        erroConexao = nil
                        configuracao = false
                    }
                    .disabled(!validar(editURL))
                    if !editURL.isEmpty && !validar(editURL) {
                        Text("Informe um endereço HTTPS válido com a porta 8000.")
                            .font(.footnote).foregroundStyle(.red)
                    }
                }
            }
            .navigationTitle("Conexão")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .cancellationAction) { Button("Cancelar") { configuracao = false } } }
        }
    }

    private func validar(_ value: String) -> Bool {
        let clean = value.trimmingCharacters(in: .whitespacesAndNewlines).trimmingCharacters(in: CharacterSet(charactersIn: "/"))
        guard let url = URL(string: clean), url.scheme?.lowercased() == "https", let host = url.host, !host.isEmpty else { return false }
        return url.port == 8000 && url.user == nil && url.password == nil && url.query == nil && url.fragment == nil
    }
}

private struct LivroWebView: UIViewRepresentable {
    let url: URL
    @Binding var erro: String?

    func makeCoordinator() -> Coordinator { Coordinator(erro: $erro) }

    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .default()
        let web = WKWebView(frame: .zero, configuration: config)
        web.navigationDelegate = context.coordinator
        web.allowsBackForwardNavigationGestures = true
        web.scrollView.contentInsetAdjustmentBehavior = .automatic
        web.load(URLRequest(url: url, cachePolicy: .reloadRevalidatingCacheData, timeoutInterval: 30))
        return web
    }

    func updateUIView(_ web: WKWebView, context: Context) {
        context.coordinator.erro = $erro
        if web.url?.absoluteString != url.absoluteString {
            web.load(URLRequest(url: url, cachePolicy: .reloadRevalidatingCacheData, timeoutInterval: 30))
        }
    }

    final class Coordinator: NSObject, WKNavigationDelegate {
        var erro: Binding<String?>
        init(erro: Binding<String?>) { self.erro = erro }
        func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) { erro.wrappedValue = nil }
        func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
            erro.wrappedValue = "Não foi possível carregar o Livro. Verifique Wi-Fi, servidor e certificado."
        }
        func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
            erro.wrappedValue = "Falha na conexão HTTPS. Verifique o endereço e a confiança do certificado."
        }
        func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
            guard let target = navigationAction.request.url else { decisionHandler(.cancel); return }
            if target.scheme == "https" && target.host == urlHost(webView.url) {
                decisionHandler(.allow)
            } else if navigationAction.navigationType == .linkActivated {
                decisionHandler(.cancel)
                UIApplication.shared.open(target)
            } else {
                decisionHandler(.cancel)
            }
        }
        private func urlHost(_ current: URL?) -> String? { current?.host }
    }
}
