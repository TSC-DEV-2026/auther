# Log — sessão e cookies

**Data:** 2026-11-30  
**Sessão:** endurecimento da sessão do admin

---

## ✅ O que foi feito

- Cada request compara o `auth_version` do access com a pessoa.
- Refresh já revogado, reapresentado depois de 15 segundos, revoga a família.
- Cookies passaram a `n7k`, `p3m` e `q9c`, com prefixo `__Host-`/`__Secure-` em HTTPS.
- O HTML do site ganhou Content-Security-Policy.

## 📁 Arquivos criados

- `backend/alembic/versions/0002_refresh_revoked_at.py` — instante em que o refresh foi revogado
- `_logs/2026-11-30_sessao-e-cookies.md`

## ✏️ Arquivos modificados

- `backend/app/core/security.py` — nomes dos cookies e folga de reuso
- `backend/app/api/cookies.py` — prazo, SameSite e limpeza dos nomes antigos
- `backend/app/api/middleware.py` — lê o cookie de CSRF pelo nome novo
- `backend/app/api/dependencies/auth.py` — recusa access com `auth_version` antigo
- `backend/app/api/routes/auth.py` — lê o refresh pelo nome novo
- `backend/app/models/refresh_token.py` — coluna `revoked_at`
- `backend/app/repositories/refresh_token_repository.py` — grava `revoked_at` e confirma a revogação da família
- `backend/app/services/auth_service.py` — trata refresh reapresentado
- `backend/tests/fakes.py` — acompanha `revoked_at`
- `backend/tests/test_auth_and_people.py` — cobre a folga e a revogação da família
- `frontend/src/services/api.ts` — lê `q9c` ou `__Host-q9c`
- `frontend/nginx.conf` — política de conteúdo no HTML

## 🗑️ Arquivos removidos

- —

## 🔗 Dependências adicionadas

- —

## ⚠️ Decisões tomadas

- Em HTTP local os cookies ficam sem prefixo, porque o navegador descarta `__Host-` e `__Secure-` sem `Secure`.
- O access usa `SameSite=Lax`. O refresh usa `SameSite=Strict` e path `/api/v1/auth`.
- O JSON do aplicativo, se existir, continua com `access_token` e `refresh_token`.

## 🐛 Problemas encontrados e soluções

- —

## 📌 Pendências / próximos passos

- Publicar a imagem e rodar a migração no servidor quando o merge for aceito. Quem já estava logado entra de novo.
