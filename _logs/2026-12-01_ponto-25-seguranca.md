# Ponto 25 — CSP e janela HS256

- CSP do site: remove `style-src 'unsafe-inline'` (Auther não usa `style={{}}`); adiciona `frame-src`/`worker-src` `'none'`
- Aviso no boot se `JWT_ACCEPT_HS256=true` em produção
- `.env.example` lembra de desligar a flag após a janela EdDSA
