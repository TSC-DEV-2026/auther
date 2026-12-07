# Log — mensagens em toast

**Data:** 2026-12-07  
**Sessão:** ajuste visual

---

## ✅ O que foi feito

- Mensagens de erro, aviso e sucesso passam a aparecer em toast no canto inferior direito, igual ao helper
- Erros de ações (POST/PUT/PATCH/DELETE) são mostrados pelo interceptor do axios; sessão expirada vira aviso
- Erros de leitura (lista, cadastro, confirmação de e-mail) e validações locais são mostrados pela própria tela
- Definir senha leva direto para o login depois do sucesso; convite mostra "Convite enviado por e-mail."

## 📁 Arquivos criados

- `frontend/src/store/toast.store.ts` — fila de toasts (máx. 4, somem em 4,5 s)
- `frontend/src/components/ui/toaster.tsx` — exibição dos toasts

## ✏️ Arquivos modificados

- `frontend/src/App.tsx` — monta o `Toaster`
- `frontend/src/services/api.ts` — `reportActionError` no interceptor de resposta
- `frontend/src/styles/globals.css`, `tailwind.config.js` — cores `success`, `warn`, `danger`
- `frontend/src/pages/*` — mensagens na tela trocadas por toast

## 🗑️ Arquivos removidos

- —

## 🔗 Dependências adicionadas

- —

## ⚠️ Decisões tomadas

- Requisições com `skipLoader` (refresh, CSRF) não geram toast

## 🐛 Problemas encontrados e soluções

- —

## 📌 Pendências / próximos passos

- Deploy do front no servidor depois do aceite do PR
