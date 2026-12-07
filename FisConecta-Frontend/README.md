# FIS Conecta

SPA del caso 16 de Desarrollo de Aplicaciones Web, FIS–UNCP. Usa React, Tailwind y Vite, con una interfaz adaptada del prototipo de Figma.

## Iniciar el frontend

Desde `FisConecta-Frontend`, con Node.js 20 o posterior:

```powershell
npm ci
npm run dev
```

Abre la dirección local que muestra Vite. Para generar los archivos de producción, ejecuta `npm run build`. El resultado queda en `dist/`. El servidor que lo hospede debe reenviar las rutas de la SPA a `index.html`.

## Ensayar la exposición

En el acceso elige **Administrador** dentro de **Demostración con datos ficticios**. Esta modalidad guarda los cambios en el navegador y funciona con Django apagado.

1. En **Ofertas**, pulsa **Publicar oferta**. Usa **Cargar ejemplo de Figma**, comprueba la vista previa y pulsa **Publicar oferta**.
2. Pulsa **Ver como estudiante**. Abre **Ver ofertas**, localiza la práctica de desarrollo backend y entra a **Ver detalle**.
3. Pulsa **Postular** y **Enviar postulación**. El perfil ficticio ya cumple los requisitos para postular. Puedes editarlo desde **Mi perfil**.
4. Pulsa **Ver como administrador**. En la oferta, entra a **Ver candidatos** y abre el perfil de la postulante.
5. Pulsa **Cambiar estado**, elige **Seleccionado** y guarda. Vuelve al rol estudiante y abre **Mis postulaciones** para ver el resultado y su historial.

Para repetir la exposición en el mismo navegador, publica una oferta nueva con un título diferente. Las dos cuentas de demostración comparten el estado local.

## Usar la API real

El modo normal usa las cuentas de Django y JWT. Inicia PostgreSQL, configura las variables de base de datos de `FisConecta-Backend/.env-example` en un archivo `.env` en esa carpeta e instala sus dependencias en un entorno virtual. Después, desde el backend:

```powershell
python manage.py migrate
python manage.py cargar_catalogos
python manage.py createsuperuser
python manage.py runserver
```

Vite reenvía `/api` y `/media` a `http://127.0.0.1:8000` en desarrollo. Si Django usa otro puerto, configura `DJANGO_PROXY_TARGET` en `FisConecta-Frontend/.env.local`. Registra la cuenta del estudiante con su correo institucional `@uncp.edu.pe`. Desde la cuenta administradora, registra una empresa activa antes de crear ofertas.

Para postular, la API requiere código, ciclo y promedio académicos, al menos tres tecnologías y una URL de GitHub guardada. El CV, las áreas de interés y la disponibilidad completan el perfil. El backend controla la visibilidad y las transiciones de estados para ambos roles.

Para un despliegue que use un servidor de API en otro dominio, define `VITE_API_BASE_URL` antes de compilar y permite ese origen del frontend en CORS de Django. Usa `VITE_ENABLE_DEMO=false` para ocultar el acceso de demostración. Puedes consultar la API de Django en `/api/docs/`.
