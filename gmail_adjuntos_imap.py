import os
import re
import csv
import time
import email
import imaplib
import logging
import zipfile
import shutil
import email.header
from datetime import datetime
from pathlib import Path

import schedule
import config_gmail as config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

MESES_ES = {
    1: "Enero",    2: "Febrero",   3: "Marzo",      4: "Abril",
    5: "Mayo",     6: "Junio",     7: "Julio",       8: "Agosto",
    9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre",
}

CSV_CABECERA = ["fecha", "remitente_nombre", "remitente_email",
                "asunto", "nombre_archivo", "tamaño_bytes", "ruta"]


def sanitizar_nombre(texto: str) -> str:
    """Elimina caracteres inválidos para nombres de archivo/carpeta en Windows."""
    texto = re.sub(r'[\\/:*?"<>|]', "_", texto)
    return texto.strip(". ") or "Desconocido"


def decodificar_header(valor: str) -> str:
    partes = email.header.decode_header(valor or "")
    resultado = []
    for parte, charset in partes:
        if isinstance(parte, bytes):
            resultado.append(parte.decode(charset or "utf-8", errors="replace"))
        else:
            resultado.append(parte)
    return "".join(resultado)


def extraer_remitente(from_header: str):
    """Devuelve (nombre, email) a partir de la cabecera From."""
    from_header = decodificar_header(from_header)
    match = re.match(r'"?([^"<]+?)"?\s*<([^>]+)>', from_header)
    if match:
        return match.group(1).strip(), match.group(2).strip().lower()
    correo = from_header.strip().lower().strip("<>")
    return correo.split("@")[0], correo


def nombre_carpeta_para(nombre: str, correo: str) -> str:
    """Devuelve el nombre de carpeta para este remitente."""
    correo_lower = correo.lower()
    if correo_lower in config.NOMBRES_CARPETA:
        return config.NOMBRES_CARPETA[correo_lower]
    texto = nombre.strip() if nombre.strip() else correo_lower.split("@")[0]
    return sanitizar_nombre(texto)


def extension_permitida(nombre_archivo: str) -> bool:
    """Comprueba si la extensión está en la lista permitida (vacía = todo)."""
    if not config.EXTENSIONES_PERMITIDAS:
        return True
    ext = os.path.splitext(nombre_archivo)[1].lower()
    return ext in [e.lower() for e in config.EXTENSIONES_PERMITIDAS]


def carpeta_destino_para(nombre_remitente: str, ahora: datetime) -> str:
    """
    Devuelve la ruta completa donde guardar los adjuntos.
    Con ORGANIZAR_POR_FECHA=True:  CARPETA_BASE/Remitente/2026/Junio/
    Sin ORGANIZAR_POR_FECHA:       CARPETA_BASE/Remitente/
    """
    base = os.path.join(config.CARPETA_BASE, nombre_remitente)
    if config.ORGANIZAR_POR_FECHA:
        anio = str(ahora.year)
        mes  = MESES_ES[ahora.month]
        return os.path.join(base, anio, mes)
    return base


def guardar_adjunto(datos: bytes, nombre_archivo: str, carpeta: str) -> str:
    """Guarda los bytes del adjunto en disco, evitando sobreescribir."""
    os.makedirs(carpeta, exist_ok=True)
    nombre_archivo = sanitizar_nombre(nombre_archivo)
    ruta = os.path.join(carpeta, nombre_archivo)

    if os.path.exists(ruta):
        nombre_base, ext = os.path.splitext(nombre_archivo)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_archivo = f"{nombre_base}_{ts}{ext}"
        ruta = os.path.join(carpeta, nombre_archivo)

    with open(ruta, "wb") as f:
        f.write(datos)
    return ruta


def ruta_csv() -> str:
    return os.path.join(config.CARPETA_BASE, "historial_adjuntos.csv")


def registrar_en_csv(nombre: str, correo: str, asunto: str,
                     nombre_archivo: str, tamaño: int, ruta: str):
    """Añade una fila al CSV de historial."""
    if not config.REGISTRO_CSV:
        return
    csv_path = ruta_csv()
    existe = os.path.exists(csv_path)
    os.makedirs(config.CARPETA_BASE, exist_ok=True)
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_CABECERA)
        if not existe:
            writer.writeheader()
        writer.writerow({
            "fecha":            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "remitente_nombre": nombre,
            "remitente_email":  correo,
            "asunto":           asunto,
            "nombre_archivo":   nombre_archivo,
            "tamaño_bytes":     tamaño,
            "ruta":             ruta,
        })


def comprimir_meses_anteriores():
    """
    Busca carpetas de meses anteriores y las comprime en un .zip.
    Estructura esperada: CARPETA_BASE / Remitente / Año / Mes /
    Solo comprime si el mes NO es el actual.
    """
    if not config.ZIP_MESES_ANTERIORES or not config.ORGANIZAR_POR_FECHA:
        return

    ahora   = datetime.now()
    mes_act = MESES_ES[ahora.month]
    anio_act = str(ahora.year)

    carpeta_base = Path(config.CARPETA_BASE)
    if not carpeta_base.exists():
        return

    zips_creados = 0

    for remitente_dir in carpeta_base.iterdir():
        if not remitente_dir.is_dir():
            continue
        for anio_dir in remitente_dir.iterdir():
            if not anio_dir.is_dir() or not anio_dir.name.isdigit():
                continue
            for mes_dir in anio_dir.iterdir():
                if not mes_dir.is_dir():
                    continue

                es_mes_actual = (anio_dir.name == anio_act and
                                 mes_dir.name == mes_act)
                if es_mes_actual:
                    continue  # No tocar el mes actual

                # Ya existe el zip?
                zip_path = anio_dir / f"{mes_dir.name}.zip"
                if zip_path.exists():
                    continue  # Ya fue comprimido antes

                # Comprimir
                try:
                    archivos = list(mes_dir.rglob("*"))
                    archivos_reales = [f for f in archivos if f.is_file()]
                    if not archivos_reales:
                        continue

                    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                        for archivo in archivos_reales:
                            zf.write(archivo, archivo.relative_to(mes_dir))

                    # Borrar la carpeta original tras comprimir
                    shutil.rmtree(mes_dir)
                    log.info(f" Comprimido: {zip_path.name}  "
                             f"({len(archivos_reales)} archivos) → {zip_path.parent}")
                    zips_creados += 1

                except Exception as e:
                    log.warning(f"  Error al comprimir {mes_dir}: {e}")

    if zips_creados:
        log.info(f"ZIP automático: {zips_creados} carpeta(s) comprimida(s).")


def conectar_imap() -> imaplib.IMAP4_SSL:
    imap = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    imap.login(config.GMAIL_USER, config.GMAIL_APP_PASSWORD)
    return imap


def procesar_correos():
    """Conecta con Gmail, busca correos con adjuntos y los descarga."""
    log.info("Revisando correo en Gmail (IMAP)...")
    ahora = datetime.now()

    try:
        imap = conectar_imap()
    except Exception as e:
        log.error(f"No se pudo conectar a Gmail: {e}")
        log.error("Revisa el usuario y la contraseña de aplicación en config_gmail.py")
        return

    try:
        imap.select(config.CARPETA_IMAP)

        criterio = "UNSEEN" if config.SOLO_NO_LEIDOS else "ALL"
        status, mensajes_ids = imap.search(None, criterio)

        if status != "OK" or not mensajes_ids[0]:
            log.info("No hay correos nuevos con adjuntos.")
            return

        ids = mensajes_ids[0].split()
        log.info(f"Correos encontrados: {len(ids)}")

        descargados = 0
        procesados  = 0

        for uid in ids:
            try:
                status, datos = imap.fetch(uid, "(RFC822)")
                if status != "OK":
                    continue

                msg = email.message_from_bytes(datos[0][1])

                from_header    = msg.get("From", "")
                nombre, correo = extraer_remitente(from_header)
                asunto         = decodificar_header(msg.get("Subject", "(sin asunto)"))
                nombre_carpeta = nombre_carpeta_para(nombre, correo)
                carpeta        = carpeta_destino_para(nombre_carpeta, ahora)

                tiene_adjunto_guardado = False

                for parte in msg.walk():
                    nombre_archivo = parte.get_filename()
                    if not nombre_archivo:
                        continue

                    nombre_archivo = decodificar_header(nombre_archivo)

                    if not extension_permitida(nombre_archivo):
                        log.info(f"  Omitido (extensión): {nombre_archivo}")
                        continue

                    datos_adjunto = parte.get_payload(decode=True)
                    if datos_adjunto is None:
                        continue

                    ruta   = guardar_adjunto(datos_adjunto, nombre_archivo, carpeta)
                    tamaño = len(datos_adjunto)

                    log.info(f"  ✔ Guardado: {ruta}  "
                             f"({tamaño // 1024} KB | de: {nombre} | {asunto})")

                    registrar_en_csv(nombre, correo, asunto,
                                     nombre_archivo, tamaño, ruta)

                    descargados += 1
                    tiene_adjunto_guardado = True

                if tiene_adjunto_guardado:
                    procesados += 1
                    if config.MARCAR_LEIDO:
                        imap.store(uid, "+FLAGS", "\\Seen")

            except Exception as e:
                log.warning(f"  Error procesando un correo: {e}")
                continue

        log.info(
            f"Revisión completada. "
            f"Correos con adjuntos: {procesados} | "
            f"Adjuntos descargados: {descargados}"
        )

    except Exception as e:
        log.error(f"Error durante la revisión: {e}")
    finally:
        try:
            imap.logout()
        except Exception:
            pass

    # ZIP de meses anteriores (al final de cada revisión)
    comprimir_meses_anteriores()


def main():
    log.info(" Descargador de Adjuntos Gmail v2.0")
    log.info(f"Cuenta             : {config.GMAIL_USER}")
    log.info(f"Carpeta destino    : {config.CARPETA_BASE}")
    log.info(f"Intervalo          : cada {config.INTERVALO_MIN} minutos")
    log.info(f"Solo no leídos     : {config.SOLO_NO_LEIDOS}")
    log.info(f"Organizar por fecha: {config.ORGANIZAR_POR_FECHA}")
    log.info(f"Registro CSV       : {config.REGISTRO_CSV}")
    log.info(f"ZIP meses ant.     : {config.ZIP_MESES_ANTERIORES}")
    procesar_correos()

    schedule.every(config.INTERVALO_MIN).minutes.do(procesar_correos)

    while True:
        schedule.run_pending()
        time.sleep(30)

if __name__ == "__main__":
    main()
