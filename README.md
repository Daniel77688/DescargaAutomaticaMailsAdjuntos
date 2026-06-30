# Descargador Automático de Adjuntos de Gmail

Este script de Python se conecta a tu cuenta de Gmail mediante IMAP, vigila los correos recibidos (nuevos o leídos, según se configure) y descarga de forma automática los archivos adjuntos organizándolos en carpetas locales según el remitente y la fecha.

## Requisitos previos

1. **Instalar Python**: Asegúrate de tener Python instalado en tu sistema.
2. **Instalar dependencias**: Abre una terminal en esta carpeta y ejecuta:
   ```bash
   pip install schedule
   ```

## Configuración

Antes de ejecutar el script, debes configurar el archivo `config_gmail.py` con tus credenciales e indicaciones:

1. **`GMAIL_USER`**: Tu dirección de correo electrónico de Gmail.
2. **`GMAIL_APP_PASSWORD`**: Tu Contraseña de aplicación de Google de 16 caracteres (requiere tener activa la Verificación en dos pasos en tu cuenta de Google).
3. **`CARPETA_BASE`**: La ruta absoluta de la carpeta en tu ordenador donde quieres guardar los adjuntos.
4. **`INTERVALO_MIN`**: Cada cuántos minutos quieres que el script revise nuevos correos.

_Puedes revisar y ajustar otras opciones de configuración en el propio archivo `config_gmail.py` (ej. marcar como leído, filtrar por extensiones, organizar carpetas por fecha, etc)._

## Cómo ejecutar la aplicación

### Modo normal (consola visible)

Para arrancar el script y ver los logs en vivo en la consola, ejecuta:

```bash
python gmail_adjuntos_imap.py
```

### Modo silencioso (en segundo plano - Windows)

Si estás en Windows y quieres que se ejecute de forma invisible en segundo plano:

1. Edita el archivo `gmail_inicio_imap.vbs` y reemplaza `"ruta\gmail_adjuntos_imap.py"` por la ruta real a tu script.
2. Haz doble clic sobre `gmail_inicio_imap.vbs` para iniciarlo.
