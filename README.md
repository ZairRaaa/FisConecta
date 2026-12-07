# FIS Conecta

Bolsa de prácticas preprofesionales de la Facultad de Ingeniería de Sistemas de la UNCP.

- [Frontend en React y Tailwind](FisConecta-Frontend/README.md)
- Backend Django REST en `FisConecta-Backend`
- `render.yaml` y `Dockerfile` despliegan el frontend y la API en una sola URL y conectan el servicio con PostgreSQL.

## Render

El Blueprint define un servicio web y una base PostgreSQL gratuita en la misma región. Django aplica migraciones, carga los catálogos y crea la cuenta inicial de coordinación al arrancar. Las variables `DATABASE_URL`, `DJANGO_SECRET_KEY` y `DJANGO_SUPERUSER_PASSWORD` se gestionan en Render.

Inicia sesión con `coordinacion@fisconecta.test` y el valor de `DJANGO_SUPERUSER_PASSWORD` de **Environment** en el servicio web. Cambia esa contraseña en el administrador de Django antes de compartir la cuenta. El registro del estudiante usa un correo de la UNCP.

Los PDF se guardan en la base de datos. La descarga requiere sesión de estudiante propietario o de coordinación. Las notificaciones dentro de la plataforma están disponibles y el envío por correo requiere configurar un proveedor.

El plan gratuito de PostgreSQL vence a los 30 días. Consulta la fecha real de expiración en el panel de la base de datos.
