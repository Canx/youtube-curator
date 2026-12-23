# 🌱 YouTube Curator

**Reeduca el algoritmo de YouTube de tus hijos en positivo — 100% local, privado y gratuito.**

YouTube Curator es una aplicación web local pensada para padres y madres que quieren mejorar el feed de YouTube y YouTube Shorts de sus hijos sin limitarse a prohibir: audita qué está alimentando su algoritmo, detecta contenido tóxico o *brainrot* y te permite **sembrar señales positivas** (Likes, suscripciones y playlists) adaptadas a la edad de cada hijo mediante la **YouTube Data API v3**.

---

## ✨ Qué hace

- **Multi-perfil por edad (`6–9`, `10–12`, `13–15`, `16+`):** gestiona varios hijos desde un mismo panel, con nombre, fecha de nacimiento y ajuste manual opcional de franja.
- **Auditoría del perfil:** revisa suscripciones y últimos *Me gusta* con clasificación automática (`growth`, `neutral`, `toxic`) y permite desuscribir o quitar likes con un clic.
- **Descubrimiento y siembra guiada:**
  - **Pilares de crecimiento personal** editables por perfil.
  - **Packs de categorías por edad:** ciencia, ingeniería, deporte y mentalidad, historia, creatividad, **arte de relacionarse** (filtrando contenido tóxico tipo *red pill* / manipulación) e **idiomas e inmersión** (búsqueda en español, inglés, francés, alemán, italiano o japonés).
  - **Descubrimiento de nuevos creadores** alineado con la categoría elegida (excluyendo canales tóxicos y a los que ya está suscrito).
  - **Acciones en 1 clic:** `👍 Sembrar Like`, `➕ Suscribir` y `📋 Añadir a playlist` (con enlace directo para compartir al móvil).
- **100% local y privado:** todos los tokens OAuth y la base de datos SQLite (`backend/data/`) viven únicamente en tu ordenador.

---

## ⚠️ Compatibilidad importante (Brand Accounts vs Family Link)

- **Funciona al 100%** con **perfiles / canales secundarios (Brand Accounts)** dentro de tu cuenta de Google de adulto (el caso típico de perfiles compartidos en Smart TV / Chromecast TV).
- **Limitación de Google en Family Link:** la YouTube Data API v3 bloquea OAuth (`403 unsupportedSupervisedAccount`) en cuentas supervisadas de menores. Para el móvil con Family Link, puedes activar el límite diario de Shorts desde *YouTube → Ajustes → Centro Familiar* y compartirle las playlists generadas desde esta app.

---

## 🚀 Instalación rápida

### Requisitos
- Python 3.11+ y [`uv`](https://docs.astral.sh/uv/)
- Node.js 20+ y `npm`
- Un archivo `client_secret.json` gratuito de Google Cloud (3 minutos, pasos abajo)

### 1. Conseguir `client_secret.json` (gratis)

1. Entra en [Google Cloud Console](https://console.cloud.google.com/) con **tu cuenta de Google de adulto**.
2. Crea un proyecto nuevo (ej. `youtube-curator-casa`) y selecciónalo.
3. En **APIs y servicios → Biblioteca**, busca **YouTube Data API v3** y pulsa **Habilitar**.
4. En **Google Auth Platform → Público (Audience)** *(o Pantalla de consentimiento OAuth)*:
   - Público: **Externo** (*External*).
   - Nombre de la app: `YouTube Curator`.
   - En **Usuarios de prueba (Test users)**, añade **tu correo Gmail** (imprescindible para iniciar sesión en modo pruebas).
   - En **Alcances (Scopes)**, añade `https://www.googleapis.com/auth/youtube.force-ssl`.
5. En **Clientes → Crear cliente OAuth**:
   - Tipo de aplicación: **Aplicación web** (*Web application*).
   - URI de redireccionamiento autorizado:
     `http://localhost:8010/api/auth/callback`
6. Descarga el JSON y guárdalo en:
   `backend/client_secret.json`

### 2. Instalar dependencias y arrancar

```bash
# Instalar dependencias (solo la primera vez)
cd backend && uv sync --extra dev && cd ..
cd frontend && npm install && cd ..

# Arrancar backend (:8010) y frontend (:5175) en un solo comando
./start.sh
```

Abre **[http://localhost:5175](http://localhost:5175)**, pulsa **Conectar perfil de YouTube**, elige el canal/perfil de tus hijos y configura su nombre y edad en **✏️ Editar perfil**.

---

## 🧪 Tests y stack

- **Backend:** Python, FastAPI, SQLite, `google-api-python-client`
- **Frontend:** React, TypeScript, Vite, Vanilla CSS

```bash
# Tests backend
cd backend && uv run pytest

# Tests frontend y build
cd frontend && npm test && npm run build
```

## 📄 Licencia

[MIT](LICENSE)
