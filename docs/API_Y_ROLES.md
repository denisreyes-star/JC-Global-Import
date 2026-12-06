# API, pipeline y roles — JC Global Import (Semana 5)

Documentación interactiva (Swagger): `/api/docs/` — esquema OpenAPI: `/api/schema/`.

## Credenciales de demostración

| Rol | Usuario | Contraseña |
|---|---|---|
| Administrador | `admin` | `Admin123!` |
| Vendedor | `vendedor1` | `Vendedor123!` |
| Vendedor | `vendedor2` | `Vendedor123!` |

Se crean con `python manage.py seed_demo` (22 leads ficticios con interacciones).

## Endpoints

| Método | Ruta | Rol | Descripción |
|---|---|---|---|
| POST | `/api/auth/token/` | Público | Inicia sesión; devuelve `access`, `refresh` y `user.rol` |
| GET / POST | `/api/leads/` | Ambos | Lista los leads visibles / registra un lead (siempre nace *nuevo*) |
| GET / PUT / PATCH | `/api/leads/{id}/` | Ambos | Detalle y edición; PATCH `asignado_a` asigna responsable |
| PATCH | `/api/leads/{id}/estado/` | Ambos (lead propio) | Cambia el estado según el pipeline |
| GET / POST | `/api/leads/{id}/interacciones/` | Ambos (POST solo lead propio) | Historial y registro de interacciones |
| GET | `/api/metricas/` | Ambos | Métricas del embudo (Vendedor: sus leads; Administrador: todo) |
| GET | `/api/usuarios/` | Administrador | Usuarios asignables a un lead |
| POST | `/api/leads/publico/` | Público | Formulario de la landing |
| GET / POST | `/api/paquetes/` | Ambos | Paquetes del personal |
| PATCH | `/api/paquetes/{id}/estado/` | Ambos | Avanza el trayecto (solo el Administrador retrocede) |
| GET | `/api/rastreo/{guia}/` | Público | Rastreo por guía |

## Pipeline de ventas (RN-11)

| Estado actual | Puede pasar a |
|---|---|
| Nuevo | Contactado, Perdido |
| Contactado | Cotizado, Perdido |
| Cotizado | Ganado, Perdido |
| Ganado | — (estado final) |
| Perdido | — (estado final) |

Cualquier otra transición responde **400** con un mensaje claro. Para pasar a Ganado debe existir al menos una interacción registrada por el vendedor (RN-01). Cada cambio de estado registra automáticamente una interacción de tipo `cambio_estado` (RN-12).

## Permisos por rol

| Acción | Administrador | Vendedor |
|---|---|---|
| Ver leads | Todos | Los asignados a él y los sin responsable |
| Registrar y editar leads | Sí | Sí |
| Asignar un lead a otro usuario | Sí | No (403); solo puede asignarse uno sin responsable |
| Cambiar estado / registrar interacciones | Cualquier lead | Solo sus leads (403 si no lo son) |
| Ver métricas | De todo el negocio | Solo de sus leads |
| Listar usuarios | Sí | No (403) |

Un lead que el usuario no puede ver responde **404**; una acción no permitida sobre un lead visible responde **403**; sin token, **401**.

## Ejecución local

```bash
docker compose up --build
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py seed_demo
docker compose exec backend python manage.py test      # 71 pruebas
```

Frontend: `cd frontend && npm install && npm run dev` con `VITE_USE_MOCKS=false` y `VITE_API_URL=http://localhost:8000/api`.

## Pruebas de la API (Postman)

Importar `docs/JC_Global_Import_CRM.postman_collection.json` y ajustar la variable `base_url` (local: `http://localhost:8000`). Los casos CP-01 a CP-14 se ejecutan en orden.
