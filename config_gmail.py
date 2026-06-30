# Tu dirección de Gmail
GMAIL_USER = "[EMAIL_ADDRESS]"

# Contraseña de APLICACIÓN de Google (NO tu contraseña normal de Gmail)
# Cómo obtenerla:
#   1. Ve a https://myaccount.google.com/security
#   2. Activa "Verificación en dos pasos" (obligatorio)
#   3. Busca "Contraseñas de aplicaciones"
#   4. Crea una nueva > elige "Correo" y pon un nombre
#   5. Copia aquí la contraseña de 16 letras que aparece (sin espacios)
GMAIL_APP_PASSWORD = "[PASSWORD]"

# Carpeta de Gmail a vigilar (normalmente "INBOX")
# Otras opciones: "[Gmail]/Todos los correos", "[Gmail]/Enviados", etc.
CARPETA_IMAP = "INBOX"

# Carpeta local donde se guardarán los adjuntos (subcarpetas por remitente)
CARPETA_BASE = r"ruta/carpeta"

# Cada cuántos minutos revisar el correo
INTERVALO_MIN = 5

# True = solo procesa correos no leídos (recomendado para no duplicar)
SOLO_NO_LEIDOS = True

# True = marca el correo como leído después de descargar sus adjuntos
MARCAR_LEIDO = True

# Extensiones que quieres descargar (deja [] para descargar TODAS)
# Ejemplo: [".pdf", ".docx", ".xlsx", ".jpg", ".png", ".zip"]
EXTENSIONES_PERMITIDAS = []

# Nombres personalizados de carpeta por remitente (opcional)
# Si el correo del remitente está aquí, usará ese nombre en vez del suyo
NOMBRES_CARPETA = {
    # "pepe@gmail.com": "Pepe",
    # "empresa@dominio.com": "Empresa Importante",
}

# Organizar adjuntos en subcarpetas por año y mes
# True > CARPETA_BASE / Remitente / 2026 / Junio / archivo.pdf
# False > CARPETA_BASE / Remitente / archivo.pdf
ORGANIZAR_POR_FECHA = True

# Guardar un registro CSV con todo lo descargado
# Se crea en: CARPETA_BASE / historial_adjuntos.csv
# Columnas: fecha, remitente, email, asunto, archivo, tamaño, ruta
REGISTRO_CSV = True

# Comprimir automáticamente en .zip las carpetas de meses anteriores
# (solo comprime meses ya cerrados, nunca el mes actual)
# Ejemplo: la carpeta "Mayo" se zipa cuando ya estamos en Junio
ZIP_MESES_ANTERIORES = True
