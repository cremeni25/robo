"""Teste de fumaça (somente leitura) do Robô Global em produção.

Confere o site e a API atuais (repositório cremeni25/robo-global-human-dashboard).
O antigo B1/Core (/status, /public/nichos, /go/...) foi substituído e não é mais testado aqui.
Run: python scripts/smoke_b1_core.py
Sem escrita, compras, cliques registrados, dados pessoais ou conversões artificiais.
"""
import json
import sys
import time
import urllib.error
import urllib.request

API = "https://api.roboglobal.com.br"
SITE = "https://www.roboglobal.com.br"


def get(url, *, timeout=60):
    req = urllib.request.Request(url, headers={"Accept": "application/json, text/html", "User-Agent": "RoboGlobal-ReadOnlySmoke/2"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(2_000_000)
    except urllib.error.HTTPError as e:
        return e.code, e.read(2000)


def check(url, expected, validate=None, *, tentativas=3):
    for i in range(tentativas):
        try:
            status, body = get(url)
        except (urllib.error.URLError, TimeoutError) as e:
            status, body = None, str(e).encode()
        if status == expected:
            break
        if i < tentativas - 1:
            time.sleep(20)  # serviço pode estar acordando
    assert status == expected, f"{url}: esperado {expected}, veio {status}: {body[:250]!r}"
    if validate:
        validate(json.loads(body))
    print(f"PASS {status} {url}")


def health(d):
    assert d.get("status") == "ok", d


def catalogo(d):
    temas, detalhes = d.get("temas"), d.get("detalhes")
    assert isinstance(temas, list) and temas, "sem temas"
    assert isinstance(detalhes, dict) and detalhes, "sem detalhes"
    cursos = 0
    for slug, p in detalhes.items():
        esc = p.get("escolhas") or []
        assert len(esc) == 3, f"{slug}: {len(esc)} opções (esperado 3)"
        for e in esc:
            for loja in e.get("lojas") or [e["oferta"]]:
                assert loja["url"].startswith("/r/"), f"{slug}: link sem rastreio {loja['url']}"
        for a in p.get("aprender") or []:
            assert a["url"].startswith("/r/"), f"{slug}: curso sem rastreio"
            cursos += 1
    assert cursos > 0, "nenhum curso/e-book (Hotmart) no catálogo"
    print(f"     {len(temas)} temas, {len(detalhes)} dores, {cursos} cursos/e-books")


def main():
    check(API + "/health", 200, health)
    check(API + "/public/catalogo", 200, catalogo)
    # Id inexistente não pode redirecionar para loja.
    check(API + "/r/00000000-0000-4000-8000-000000000000", 404)
    for pagina in ("/", "/cursos", "/sobre"):
        check(SITE + pagina, 200)
    print("OK: site e API do Robô Global respondendo")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("FAIL:", e)
        sys.exit(1)
