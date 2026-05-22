# CLAUDE.md — StreamCore

Guide de référence pour les assistants IA travaillant sur ce dépôt.

---

## Vue d'ensemble du projet

**StreamCore** est un système de gestion IPTV sécurisé composé de :
- Un **backend FastAPI** (Python 3) exposant une API REST
- Un **frontend React 19** avec Tailwind CSS
- Une base de données **MongoDB** (via le driver async Motor)

Fonctionnalités principales : gestion de chaînes IPTV, création de playlists, génération de codes d'accès, proxy de flux, et tableau de bord d'administration.

---

## Structure du dépôt

```
StreamCore/
├── backend/                  # Application FastAPI
│   ├── server.py             # Point d'entrée, tous les endpoints API
│   ├── models.py             # Modèles Pydantic (entités de données)
│   ├── auth.py               # JWT, hachage de mots de passe, RBAC
│   ├── iptv_generator.py     # Génération de playlists, proxy de flux
│   ├── create_admin.py       # Initialisation admin + données de démo
│   └── requirements.txt      # Dépendances Python
├── frontend/                 # Application React
│   ├── src/
│   │   ├── App.js            # Routage principal et layout
│   │   ├── contexts/
│   │   │   └── AuthContext.js        # État d'authentification global
│   │   └── components/
│   │       ├── Login.js              # Formulaire connexion/inscription
│   │       ├── IPTVGenerator.js      # Gestion chaînes et playlists
│   │       ├── AdminDashboard.js     # Interface d'administration
│   │       ├── VPNProxy.js           # Configuration proxy/VPN
│   │       └── VideoPlayer.js        # Lecteur vidéo
│   ├── package.json
│   ├── craco.config.js       # Surcharge Webpack (Create React App)
│   ├── tailwind.config.js
│   └── .env                  # URL du backend (REACT_APP_BACKEND_URL)
├── backend_test.py           # Suite de tests API complète
├── test_result.md            # Suivi des résultats de tests (YAML)
└── tests/
    └── __init__.py
```

---

## Démarrage rapide

### Prérequis
- Python 3.9+
- Node.js 18+ avec Yarn
- MongoDB en cours d'exécution sur `localhost:27017`

### Backend

```bash
cd backend
pip install -r requirements.txt

# Initialiser l'admin et les données de démo
python create_admin.py

# Démarrer le serveur (port 8001)
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

### Frontend

```bash
cd frontend
yarn install
yarn start          # Serveur de développement (port 3000)
yarn build          # Build de production
```

### Variables d'environnement

**backend/.env**
```
MONGO_URL=mongodb://localhost:27017
DB_NAME=test_database
SECRET_KEY=<clé-secrète-longue-et-aléatoire>
```

**frontend/.env**
```
REACT_APP_BACKEND_URL=http://localhost:8001
WDS_SOCKET_PORT=443
```

---

## Architecture backend

### Modèles de données (`models.py`)

| Modèle | Description |
|--------|-------------|
| `User` | Utilisateur avec rôle, mot de passe haché, config VPN |
| `IPTVChannel` | Chaîne avec URL, catégorie, qualité, clé de chiffrement |
| `Playlist` | Ensemble de chaînes avec code d'accès et expiration |
| `AccessCode` | Code unique lié à une playlist, avec limite d'utilisation |
| `ProxyConfig` | Configuration proxy/VPN (HTTP, SOCKS4, SOCKS5) |

**Enums importants :**
- `UserRole` : `ADMIN`, `USER`, `VIEWER`
- `ChannelCategory` : `SPORTS`, `NEWS`, `MOVIES`, `SERIES`, `KIDS`, `MUSIC`, `DOCUMENTARY`, `GENERAL`

Tous les documents utilisent des IDs UUID (pas les ObjectId MongoDB).

### Authentification (`auth.py`)

- **JWT Bearer tokens**, expiration de 30 minutes
- Payload JWT : `{sub: user_id, role: role_value, exp: timestamp}`
- Hachage des mots de passe avec **bcrypt** via `passlib`
- Contrôle d'accès basé sur les rôles via des dépendances FastAPI :
  - `get_current_user` — tout utilisateur authentifié
  - `require_role(UserRole.USER)` — utilisateur ou admin
  - `admin_required` — admin uniquement

### Endpoints API (`server.py`)

| Méthode | Chemin | Rôle requis | Description |
|---------|--------|-------------|-------------|
| POST | `/api/auth/register` | Aucun | Inscription |
| POST | `/api/auth/login` | Aucun | Connexion, retourne JWT |
| GET | `/api/auth/me` | Authentifié | Profil utilisateur courant |
| GET | `/api/channels` | Authentifié | Liste des chaînes actives |
| POST | `/api/channels` | USER | Créer une chaîne |
| POST | `/api/channels/bulk` | USER | Création en lot |
| DELETE | `/api/channels/{id}` | USER | Supprimer une chaîne |
| GET | `/api/playlists` | Authentifié | Liste des playlists |
| POST | `/api/playlists` | USER | Créer une playlist |
| GET | `/api/access-codes` | Authentifié | Liste des codes d'accès |
| POST | `/api/access-codes` | USER | Générer un code d'accès |
| GET | `/api/playlist/{code}/m3u8` | Public | Exporter en M3U8 |
| GET | `/api/playlist/{code}/json` | Public | Exporter en JSON |
| GET | `/api/stream/proxy/{token}/{url}` | Public | Proxy de flux sécurisé |
| GET | `/api/admin/stats` | ADMIN | Statistiques système |
| GET | `/api/admin/users` | ADMIN | Gestion des utilisateurs |
| PUT | `/api/admin/users/{id}/role` | ADMIN | Modifier le rôle d'un utilisateur |

### Proxy de flux (`iptv_generator.py`)

- Validation des URLs de flux via des requêtes HTTP HEAD asynchrones (`aiohttp`)
- Génération de playlists M3U8 avec URLs de flux chiffrées en base64
- Vérification de signature SHA256 pour les tokens de flux
- Encodage base64 des URLs pour le proxy

### Conventions de gestion des erreurs

Utiliser `HTTPException` de FastAPI avec les codes appropriés :
- `400` — données invalides
- `401` — non authentifié
- `403` — droits insuffisants
- `404` — ressource introuvable
- `410` — ressource expirée (code d'accès)
- `429` — limite d'utilisation atteinte

### Collections MongoDB

| Collection | Contenu |
|------------|---------|
| `users` | Comptes utilisateurs |
| `channels` | Chaînes IPTV |
| `playlists` | Playlists et leur contenu |
| `access_codes` | Codes d'accès avec limites |
| `proxy_configs` | Configurations proxy/VPN |

---

## Architecture frontend

### Gestion de l'authentification (`AuthContext.js`)

- Contexte React centralisé pour l'état d'authentification
- Token JWT stocké dans `localStorage`
- Injection automatique du token `Bearer` dans les headers axios
- Validation de session au chargement de l'application

### Routage (`App.js`)

```
/login              → Login (public)
/                   → IPTVGenerator (USER+)
/vpn                → VPNProxy (USER+)
/admin              → AdminDashboard (ADMIN uniquement)
```

Le composant `ProtectedRoute` gère les redirections et les vérifications de rôle via la prop `requiredRole`.

### Conventions de composants

- **Récupération des données** : `useEffect` au montage du composant
- **Formulaires** : État local avec `useState`, modale pour les ajouts/modifications
- **Variables de bascule UI** : nommées `show<NomDeLaFonctionnalité>` (ex: `showAddChannel`, `showCreatePlaylist`)
- **Thème visuel** : Fond sombre (`gray-900`, `gray-800`), texte blanc
- **Codes couleur des rôles** : rouge = admin, bleu = user, gris = viewer
- **Bibliothèque d'icônes** : `lucide-react`

### Outil de build

Craco (Create React App Configuration Override) est utilisé à la place de `react-scripts` pour permettre la personnalisation Webpack sans éjecter. Toujours utiliser `yarn start` / `yarn build` / `yarn test`.

---

## Tests

### Tests backend (`backend_test.py`)

Suite complète avec la classe `SecureIPTVTester` :

```bash
# Depuis la racine du projet
python backend_test.py
```

Couvre : inscription/connexion, CRUD des chaînes, gestion des playlists, codes d'accès, proxy de flux, opérations admin, validation RBAC.

Les résultats sont suivis dans `test_result.md` au format YAML.

### Tests frontend

```bash
cd frontend
yarn test
```

Tests unitaires via Jest/React Testing Library (infrastructure CRA standard).

---

## Conventions de code

### Backend (Python)

- Suivre PEP 8 (indentation 4 espaces)
- Les modèles de requête/réponse sont définis dans `models.py` via Pydantic v2
- Toutes les opérations de base de données sont **asynchrones** (`async/await` avec Motor)
- Les nouveaux endpoints vont dans `server.py` avec les dépendances d'auth appropriées
- Valider les URLs de flux via `iptv_generator.py` avant de les sauvegarder

### Frontend (JavaScript/React)

- Composants fonctionnels avec hooks uniquement (pas de classes)
- Indentation 2 espaces
- Toujours utiliser `axiosInstance` depuis `AuthContext` (pas d'appels axios directs)
- Les classes Tailwind CSS sont préférées aux styles inline
- Nommer les handlers `handle<Action>` (ex: `handleLogin`, `handleAddChannel`)

### Git

- Messages de commit clairs et descriptifs en anglais
- Branche de développement active : `claude/claude-md-docs-OFao9`
- Branche principale : `main`

---

## Sécurité — points d'attention

- **Ne jamais** logger ni exposer les tokens JWT ou les hachages de mots de passe
- **Ne pas** élargir `allow_origins=["*"]` en CORS sans évaluation pour la production
- Les URLs de flux sont encodées en base64 — ne pas les exposer en clair dans les logs
- `SECRET_KEY` dans `.env` doit être longue, aléatoire, et gardée secrète
- Le proxy de flux valide les tokens via signature SHA256 — ne pas contourner cette vérification

---

## Tâches de développement courantes

### Ajouter un nouvel endpoint API

1. Définir le modèle Pydantic dans `backend/models.py`
2. Implémenter l'endpoint dans `backend/server.py` avec la dépendance d'auth appropriée
3. Ajouter des tests dans `backend_test.py`
4. Mettre à jour les appels API dans les composants frontend concernés

### Ajouter un nouveau composant frontend

1. Créer le fichier dans `frontend/src/components/`
2. Utiliser `useContext(AuthContext)` pour accéder au token et aux infos utilisateur
3. Enregistrer la route dans `frontend/src/App.js`
4. Protéger avec `<ProtectedRoute requiredRole={...}>` si nécessaire

### Modifier le schéma de base de données

MongoDB ne nécessite pas de migrations formelles, mais :
- Mettre à jour le modèle Pydantic dans `models.py`
- Vérifier la rétrocompatibilité avec les documents existants
- Mettre à jour `create_admin.py` si les données de démonstration sont affectées

---

## Informations sur l'environnement de déploiement

Ce projet a été développé avec le framework **Emergent Agent** (configuration dans `.emergent/emergent.yml`). L'URL du backend de production est configurée dans `frontend/.env` via `REACT_APP_BACKEND_URL`. Il n'existe pas de configuration CI/CD ni de containerisation Docker.
