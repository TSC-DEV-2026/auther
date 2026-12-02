# Endurecimento da autenticação (Ponto 24)

## O que mudou

- JWT com `PyJWT[crypto]`, emissão EdDSA (Ed25519) e janela `JWT_ACCEPT_HS256` para HS256 legado
- Tabela `sessions` + claim `sid` no access/refresh; logout revoga só o aparelho; `logout-all` sobe `auth_version`
- CSRF rotativo (`X-CSRF-Token-New`) no site; rate limit por e-mail; `Cache-Control: no-store` nas rotas de auth
- Logs estruturados e alerta `CRITICAL event=auth_abuse_alert` por pico em memória
- UI: Sair / Sair de todos; nginx com `Cross-Origin-Opener-Policy: same-origin`

## Deploy

1. Subir código que aceita EdDSA + HS256
2. Colocar `JWT_PRIVATE_KEY` / `JWT_PUBLIC_KEY` no `.env` de produção e rebuild
3. Depois de ~30 dias: `JWT_ACCEPT_HS256=false`

Gerar chaves: `openssl genpkey -algorithm Ed25519`

## Testes

`backend/.venv/Scripts/python.exe -m pytest tests/test_auth_and_people.py tests/test_jwt_algs.py`
