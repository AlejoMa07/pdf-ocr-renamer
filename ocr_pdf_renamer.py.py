import os
import shutil
import unicodedata
from pathlib import Path
from PyPDF2 import PdfReader
from pdf2image import convert_from_path
import pytesseract
import re
import time
import sys

# =========================
# RUTAS
# =========================
carpeta_origen = r"C:\Users\Lenovo\Documents\PY\Prueba"
carpeta_final = r"C:\Users\Lenovo\Documents\PY\R final"
carpeta_errores = r"C:\Users\Lenovo\Documents\PY\Error"

os.makedirs(carpeta_final, exist_ok=True)
os.makedirs(carpeta_errores, exist_ok=True)

# Permitir UTF-8 en consola (evita error por emojis)
sys.stdout.reconfigure(encoding='utf-8')

# Ruta REAL de tu tesseract.exe
pytesseract.pytesseract.tesseract_cmd = r"C:\Users\Lenovo\Documents\TESSERACT\tesseract.exe"
os.environ['TESSDATA_PREFIX'] = r"C:\Users\Lenovo\Documents\TESSERACT\tessdata"

# =========================
# CONTADORES
# =========================
total_pdf = 0
procesados = 0
borrados_multipagina = 0
copiados_ok = 0
copiados_error = 0
renombrados_exitosos = []
no_copiados = []

inicio = time.time()

# =========================
# PROCESO PRINCIPAL
# =========================
for root, _, files in os.walk(carpeta_origen):
    for archivo in files:
        if not archivo.lower().endswith(".pdf"):
            continue

        total_pdf += 1
        ruta_pdf = os.path.join(root, archivo)

        try:
            with open(ruta_pdf, "rb") as f:
                lector = PdfReader(f)
                paginas = len(lector.pages)

            # 🗑 BORRAR PDFs con más de una página
            if paginas > 1:
                os.remove(ruta_pdf)
                borrados_multipagina += 1
                continue

            procesados += 1

            imagen = convert_from_path(
                ruta_pdf, dpi=150, first_page=1, last_page=1
            )[0]

            texto = pytesseract.image_to_string(imagen, lang="spa")
            texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()

            prefijo = None
            if "cfy" in texto:
                prefijo = "FVS"
            elif "municipio" in texto or re.search(r"830\.003\.564[\s\-]*7", texto):
                prefijo = "OPF"
            elif "certificado de cargue" in texto:
                prefijo = "OTR"
            elif "remision de cliente" in texto:
                prefijo = "CRC"

            if prefijo:
                partes = archivo.split("_", 1)
                nuevo_nombre = f"{prefijo}_{partes[1]}" if len(partes) == 2 else f"{prefijo}_{archivo}"
                destino = os.path.join(carpeta_final, nuevo_nombre)

                try:
                    shutil.copy2(ruta_pdf, destino)
                    copiados_ok += 1
                    renombrados_exitosos.append(nuevo_nombre)
                except:
                    no_copiados.append(nuevo_nombre)

            else:
                shutil.copy2(
                    ruta_pdf,
                    os.path.join(carpeta_errores, archivo)
                )
                copiados_error += 1

        except Exception as e:
            print(f"❌ Error en {archivo}: {e}")
            copiados_error += 1

# =========================
# VALIDACIÓN FINAL
# =========================
archivos_r_final = [f.name for f in Path(carpeta_final).glob("*.pdf")]
faltantes = [f for f in renombrados_exitosos if f not in archivos_r_final]

with open("renombrados_exitosos.txt", "w", encoding="utf-8") as f:
    for n in renombrados_exitosos:
        f.write(n + "\n")

fin = time.time()
duracion = int(fin - inicio)

# =========================
# RESUMEN
# =========================
print("\n RESUMEN FINAL")
print("PDFs encontrados:", total_pdf)
print("PDFs eliminados (+1 página):", borrados_multipagina)
print("PDFs de una página procesados:", procesados)
print("Copiados y renombrados:", copiados_ok - len(faltantes))
print("Copiados a Error:", copiados_error)
print("Renombrados pero no copiados:", len(faltantes))
print(f" Tiempo total: {duracion//60}m {duracion%60}s")

if faltantes:
    print("\n Archivos faltantes en R final:")
    for f in faltantes:
        print(" -", f)
