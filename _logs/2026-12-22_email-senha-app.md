# Log — e-mail de senha abre o app

**Data:** 2026-12-22
**Sessão:** link de senha para o app do SistemaPonto

---

## ✅ O que foi feito

- E-mails de definir senha, redefinir senha e confirmar e-mail com botão. O link em texto continua no corpo simples
- A lista de endereços permitidos aceita também o esquema do app (`sistemaponto://app`)

## ✏️ Arquivos modificados

- `backend/app/core/redirects.py` — aceita outros esquemas, desde que a origem esteja na lista
- `backend/app/core/config.py`, `backend/.env.example` — API do Ponto e app na lista padrão
- `backend/app/services/email_service.py` — corpo em HTML com botão
- `backend/tests/conftest.py`, `backend/tests/test_redirect.py` — teste do link do app

## ⚠️ Decisões tomadas

- A segurança continua na lista: origem fora dela é recusada, com qualquer esquema

## 📌 Pendências / próximos passos

- Em produção, incluir a URL HTTPS pública da API do Ponto em `REDIRECT_ALLOWLIST`
