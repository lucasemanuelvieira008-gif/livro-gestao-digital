"""Gera uma CA local protegida por senha e um certificado HTTPS para a rede da fazenda."""
import ipaddress
import os
import socket
import sys
from datetime import datetime, timedelta, timezone
from getpass import getpass
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID

BASE = Path(__file__).resolve().parent / "certificados"


def senha_ca():
    while True:
        senha = getpass("Crie a senha da autoridade certificadora local (mín. 10 caracteres): ")
        if len(senha) < 10:
            print("Use pelo menos 10 caracteres."); continue
        confirma = getpass("Repita a senha: ")
        if senha != confirma:
            print("As senhas não coincidem."); continue
        return senha.encode()


def autoridade():
    BASE.mkdir(exist_ok=True)
    chave_path, cert_path = BASE / "ca.key", BASE / "ca.crt"
    if chave_path.exists() and cert_path.exists():
        senha = getpass("Senha da autoridade certificadora local: ").encode()
        chave = serialization.load_pem_private_key(chave_path.read_bytes(), password=senha)
        cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
        return chave, cert
    senha = senha_ca()
    chave = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    nome = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Livro de Gestão Digital - CA local")])
    agora = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(nome).issuer_name(nome).public_key(chave.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(agora-timedelta(minutes=5))
            .not_valid_after(agora+timedelta(days=3650))
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(chave.public_key()), critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(chave.public_key()), critical=False)
            .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=False, key_encipherment=False,
                data_encipherment=False, key_agreement=False, key_cert_sign=True, crl_sign=True,
                encipher_only=None, decipher_only=None), critical=True)
            .sign(chave, hashes.SHA256()))
    chave_path.write_bytes(chave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                serialization.BestAvailableEncryption(senha)))
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return chave, cert


def gerar(ip_texto):
    ip = ipaddress.ip_address(ip_texto)
    ca_key, ca_cert = autoridade()
    server_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nomes = [x509.IPAddress(ip), x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
             x509.DNSName(socket.gethostname())]
    agora = datetime.now(timezone.utc)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Livro de Gestão Digital local")])
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(ca_cert.subject).public_key(server_key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(agora-timedelta(minutes=5))
            .not_valid_after(agora+timedelta(days=397))
            .add_extension(x509.SubjectAlternativeName(nomes), critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(server_key.public_key()), critical=False)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=False, key_encipherment=True,
                data_encipherment=False, key_agreement=False, key_cert_sign=False, crl_sign=False,
                encipher_only=None, decipher_only=None), critical=True)
            .sign(ca_key, hashes.SHA256()))
    (BASE / "servidor.crt").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (BASE / "servidor.key").write_bytes(server_key.private_bytes(serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    print("Certificado HTTPS criado para:", ip)
    print("Certificado público da CA para instalar no iPhone:", BASE / "ca.crt")
    print("NÃO compartilhe ca.key nem servidor.key.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python certificado_local.py IP_DO_COMPUTADOR (ex.: 192.168.1.20)")
    try: gerar(sys.argv[1])
    except Exception as e: sys.exit(f"Falha ao gerar certificado: {e}")
