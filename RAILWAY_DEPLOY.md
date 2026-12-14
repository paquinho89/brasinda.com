# Deploy en Railway (Backend Django + Frontend Vite)

## 1) Backend (servizo Python)

1. Crea un servizo novo en Railway apuntando a este repositorio.
2. Importante: este proxecto usa `django==4.0.3`, así que debe executar con Python 3.11 (non 3.13).
   - Xa se inclúe `nixpacks.toml` para fixar Python 3.11 en Railway.
3. No servizo backend, usa como comandos:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: Railway pode ler automaticamente `Procfile` do repo.
4. Engade un plugin de PostgreSQL no proxecto de Railway (isto crea `DATABASE_URL`).
5. Configura as variables de entorno do backend usando como base `.env.railway.example`.

Variables mínimas recomendadas:

- `SECRET_KEY`
- `DEBUG=False`
- `ALLOWED_HOSTS=.up.railway.app`
- `CSRF_TRUSTED_ORIGINS=https://<backend>.up.railway.app,https://<frontend>.up.railway.app`
- `FRONTEND_URL=https://<frontend>.up.railway.app`
- `CORS_ALLOWED_ORIGINS=https://<frontend>.up.railway.app`
- `DATABASE_URL` (xestionada por Railway ao crear Postgres)
- `EMAIL_USER`
- `EMAIL_SMTP_PASSWORD`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_KEY`
- `SUPABASE_STORAGE_BUCKET` (por defecto `media`; o bucket debe ser **público** en Supabase)

> ⚠️ **Importante:** se `DEBUG` non está en `False` ou falta `SUPABASE_URL`, as imaxes e PDFs
> gárdanse no disco local do contenedor de Railway, que é **efémero**: os ficheiros
> desaparecen en cada redeploy ou reinicio e as imaxes deixan de cargar (404).
> Ademais, `DEBUG=True` en produción expón información sensible nas páxinas de erro.

## 2) Frontend (servizo Node/Vite)

1. Crea outro servizo en Railway para `CLIENT`.
2. Configura Root Directory en `CLIENT`.
3. Comandos recomendados:
   - Build Command: `npm ci && npm run build`
   - Start Command: `npm run preview -- --host 0.0.0.0 --port $PORT`
4. Configura `VITE_GOOGLE_CLIENT_ID` no frontend.

Para a sesión, o navegador debe acceder á API no mesmo dominio do frontend,
baixo `/api/backend/`. En Vercel, `CLIENT/vercel.json` xa dirixe esta ruta a
`https://brasindacom-production.up.railway.app/`. Hai tamén unha configuración
equivalente no `vercel.json` da raíz para proxectos de Vercel cuxo Root Directory
sexa a raíz do repositorio; mantén ambas sincronizadas. Despois de cambiar a
configuración cómpre facer un novo deploy. Noutros despregamentos configura
un proxy equivalente que elimine o prefixo `/api/backend`, conserve as cookies
`Set-Cookie` e reenvíe os encabezados HTTPS ao backend. O comando de preview
de Vite non substitúe ese proxy en produción.

En desenvolvemento, o proxy de Vite dirixe esa ruta a `http://localhost:8000`.
Configura `FRONTEND_URL` no backend co URL exacto do frontend e engade calquera
outra orixe permitida a `CSRF_TRUSTED_ORIGINS`.

## 3) Importante sobre URLs hardcodeadas

As chamadas antigas a `http://localhost:8000` e ao valor de `VITE_API_BASE_URL`
redirixiranse ao proxy do mesmo dominio.

As sesións lembradas duran 30 días sen actividade e renóvanse co uso. Sen
seleccionar «Lembrar sesión», a cookie dura ata pechar o navegador. A cookie
de sesión é `HttpOnly`, `SameSite=Lax` e `Secure` cando `DEBUG=False`; os tokens
de acceso permanecen en memoria. As sesións antigas con tokens no almacenamento
local deixan de ser válidas e os usuarios deben volver iniciar sesión.

## 4) Proba rápida despois do deploy

O inicio de sesión por correo require a migración `organizador.0019_codigoacceso`.
O `Procfile` executa `migrate` no arranque; noutros despregamentos hai que executar
`python BACKEND/manage.py migrate` antes de activar a nova versión. Os códigos
anteriores deixan de ser válidos e débese solicitar un novo código de seis cifras.
O código caduca aos dez minutos, permite cinco intentos e só se pode reenviar
unha vez por minuto.

1. Abre a URL do backend e comproba que responde (por exemplo, algún endpoint público).
2. Abre `https://<frontend>/api/backend/organizador/auth/csrf/` e comproba que
   devolve JSON cun campo `csrf_token`, non o HTML da aplicación. Se devolve
   HTML, revisa o Root Directory e as regras de routing do proxecto en Vercel:
   as regras configuradas no panel poden ter prioridade sobre as do deploy.
3. Abre a URL do frontend e comproba:
   - login/creación de conta
   - listaxe de eventos
   - reserva de entrada
4. Revisa os logs de ambos servizos en Railway para detectar CORS/CSRF.

## 5) Se aparece 403 CSRF

Engade exactamente o dominio do frontend en:

- `CSRF_TRUSTED_ORIGINS`
- `CORS_ALLOWED_ORIGINS`

con protocolo `https://` incluído.
