# main.py

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
import requests
import json
import os
import platform
import time
import re
import threading
import yt_dlp
import sys

from config import *

# =========================
# VARIABLES GLOBALES
# =========================
carpeta_seleccionada = None
descarga_cancelada = False

# =========================
# FUNCIONES DE UTILIDAD
# =========================

def sanitizar_nombre_archivo(nombre):
    nombre = re.sub(r'[<>:"/\\|?*]', '', nombre)
    return nombre[:255].strip()

def obtener_fpcalc():
    """
    Retorna la ruta al ejecutable fpcalc.
    En Linux busca 'fpcalc' en el PATH; también intenta en el directorio del script.
    En Windows busca 'fpcalc.exe' en el directorio del script y luego en el PATH.
    """
    sistema = platform.system()
    base_dir = os.path.dirname(os.path.abspath(__file__))

    if sistema == "Windows":
        posibles = [
            os.path.join(base_dir, "fpcalc.exe"),
            "fpcalc.exe"
        ]
    else:  # Linux, Darwin, etc.
        posibles = [
            os.path.join(base_dir, "fpcalc"),   # por si hay un binario en la raíz
            "fpcalc"
        ]

    for p in posibles:
        if os.path.isfile(p) or (sistema != "Windows" and subprocess.run(["which", p], capture_output=True).returncode == 0):
            return p

    # Si no se encuentra, mostrar mensaje útil
    error_msg = (
        "No se encontró fpcalc.\n"
        "En Linux instálalo con: sudo pacman -S chromaprint  (Arch)\n"
        "                o: sudo apt install chromaprint   (Debian/Ubuntu)\n"
        "En Windows asegúrate de que fpcalc.exe esté en la misma carpeta del programa."
    )
    raise Exception(error_msg)

def generar_fingerprint(archivo):
    comando = [obtener_fpcalc(), "-json", archivo]
    resultado = subprocess.run(comando, capture_output=True, text=True)
    if resultado.returncode != 0:
        raise Exception(resultado.stderr)
    datos = json.loads(resultado.stdout)
    duration = int(datos["duration"])
    fingerprint = datos["fingerprint"]
    return duration, fingerprint

def buscar_acoustid(archivo):
    duration, fingerprint = generar_fingerprint(archivo)
    respuesta = requests.get(
        "https://api.acoustid.org/v2/lookup",
        params={
            "client": API_KEY,
            "duration": duration,
            "fingerprint": fingerprint,
            "meta": "recordings"
        },
        headers=HEADERS
    )
    datos = respuesta.json()
    resultados = datos.get("results", [])
    if not resultados:
        return None
    mejor = resultados[0]
    recordings = mejor.get("recordings", [])
    if not recordings:
        return None
    return recordings[0]["id"]

def buscar_musicbrainz(recording_id):
    respuesta = requests.get(
        f"https://musicbrainz.org/ws/2/recording/{recording_id}",
        params={"fmt": "json", "inc": "artists+releases"},
        headers=HEADERS
    )
    datos = respuesta.json()
    artistas = []
    for artista in datos.get("artist-credit", []):
        if isinstance(artista, dict):
            nombre = artista.get("name", "")
            if nombre:
                artistas.append(nombre)
    return {
        "titulo": datos.get("title", "Desconocido"),
        "artistas": ", ".join(artistas)
    }

def obtener_top_artistas(genero):
    try:
        respuesta = requests.get(
            "https://ws.audioscrobbler.com/2.0/",
            params={
                "method": "tag.gettopartists",
                "tag": genero,
                "api_key": LASTFM_API_KEY,
                "format": "json",
                "limit": 10
            },
            timeout=10
        )
        datos = respuesta.json()
        artistas = [artista["name"] for artista in datos["topartists"]["artist"]]
        return artistas
    except:
        return []

# =========================
# FUNCIONES DE INTERFAZ
# =========================

def seleccionar_carpeta():
    global carpeta_seleccionada
    carpeta = filedialog.askdirectory()
    if not carpeta:
        return
    carpeta_seleccionada = carpeta
    ruta_label.config(text=f"Carpeta seleccionada:\n{carpeta}")
    boton_renombrar.config(state=tk.NORMAL)
    boton_descargar.config(state=tk.NORMAL)
    resultado_texto.delete("1.0", tk.END)

def renombrar_canciones():
    global carpeta_seleccionada
    if not carpeta_seleccionada:
        messagebox.showerror("Error", "Selecciona una carpeta")
        return
    resultado_texto.delete("1.0", tk.END)

    # Verificar que fpcalc está disponible antes de empezar
    try:
        obtener_fpcalc()
    except Exception as e:
        resultado_texto.insert(tk.END, f"ERROR: {str(e)}\n")
        return

    extensiones_audio = (".mp3", ".wav", ".flac", ".m4a", ".ogg")
    archivos = [
        os.path.join(carpeta_seleccionada, f)
        for f in os.listdir(carpeta_seleccionada)
        if os.path.isfile(os.path.join(carpeta_seleccionada, f))
        and f.lower().endswith(extensiones_audio)
    ]
    if not archivos:
        resultado_texto.insert(tk.END, "No hay archivos de audio en la carpeta.\n")
        return

    for archivo in archivos:
        try:
            recording_id = buscar_acoustid(archivo)
            if not recording_id:
                resultado_texto.insert(tk.END, f"No encontrado: {os.path.basename(archivo)}\n")
                continue
            metadata = buscar_musicbrainz(recording_id)
            _, ext = os.path.splitext(archivo)
            nuevo_nombre = sanitizar_nombre_archivo(f"{metadata['titulo']} - {metadata['artistas']}{ext}")
            nuevo_path = os.path.join(carpeta_seleccionada, nuevo_nombre)
            contador = 1
            while os.path.exists(nuevo_path):
                nombre_sin_ext = os.path.splitext(nuevo_nombre)[0]
                nuevo_nombre = f"{nombre_sin_ext} ({contador}){ext}"
                nuevo_path = os.path.join(carpeta_seleccionada, nuevo_nombre)
                contador += 1
            os.rename(archivo, nuevo_path)
            resultado_texto.insert(tk.END, f"✓ {os.path.basename(archivo)} -> {nuevo_nombre}\n")
            ventana.update()
            time.sleep(1/3)
        except Exception as e:
            resultado_texto.insert(tk.END, f"✗ Error: {str(e)}\n")

def descargar_musica():
    global descarga_cancelada
    descarga_cancelada = False
    boton_cancelar.config(state=tk.NORMAL)
    thread = threading.Thread(target=ventana_descarga)
    thread.daemon = True
    thread.start()

def cancelar_descarga():
    global descarga_cancelada
    descarga_cancelada = True
    resultado_texto.insert(tk.END, "\n⚠ Cancelando descarga... (se detendrá después de la canción actual)\n")
    ventana.update()
    # El botón se deshabilitará desde descargar_ejecutar al terminar

def ventana_descarga():
    global carpeta_seleccionada, descarga_cancelada

    nueva = tk.Toplevel(ventana)
    nueva.title("Descargar Música")
    nueva.geometry("700x700")
    nueva.minsize(500, 400)
    nueva.configure(bg="#1e1e1e")
    nueva.protocol("WM_DELETE_WINDOW", lambda: cancelar_descarga() or nueva.destroy())

    # Canvas + Scrollbar
    canvas = tk.Canvas(nueva, bg="#1e1e1e", highlightthickness=0)
    scrollbar = ttk.Scrollbar(nueva, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg="#1e1e1e")

    scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    canvas.bind_all("<MouseWheel>", _on_mousewheel)

    # ========== CONTENIDO ==========
    # Géneros
    tk.Label(scrollable_frame, text="Selecciona Géneros", font=("Segoe UI", 14, "bold"),
             fg="white", bg="#1e1e1e").pack(pady=10)

    frame_generos = tk.Frame(scrollable_frame, bg="#1e1e1e")
    frame_generos.pack()

    generos_vars = {}
    row, col = 0, 0
    for genero in GENEROS:
        var = tk.BooleanVar()
        generos_vars[genero] = var
        cb = tk.Checkbutton(frame_generos, text=genero, variable=var,
                            bg="#1e1e1e", fg="white", selectcolor="#1e1e1e")
        cb.grid(row=row, column=col, sticky="w", padx=5, pady=5)
        col += 1
        if col > 2:
            col = 0
            row += 1

    # Lista de artistas
    tk.Label(scrollable_frame, text="Artistas disponibles (selecciona los que quieras)",
             font=("Segoe UI", 11), fg="white", bg="#1e1e1e").pack(pady=(10, 0))

    frame_lista = tk.Frame(scrollable_frame, bg="#1e1e1e")
    frame_lista.pack(pady=5, fill="x", padx=10)

    scroll_lista = tk.Scrollbar(frame_lista)
    scroll_lista.pack(side=tk.RIGHT, fill=tk.Y)

    lista_artistas = tk.Listbox(frame_lista, width=70, height=10, selectmode=tk.EXTENDED,
                                yscrollcommand=scroll_lista.set, bg="#2a2a2a", fg="white",
                                selectbackground="#3b82f6")
    lista_artistas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scroll_lista.config(command=lista_artistas.yview)

    def cargar_artistas():
        lista_artistas.delete(0, tk.END)
        artistas_agregados = set()
        for genero, var in generos_vars.items():
            if var.get():
                lista_artistas.insert(tk.END, f"=== {genero} ===")
                artistas = obtener_top_artistas(genero)
                for artista in artistas:
                    if artista not in artistas_agregados:
                        lista_artistas.insert(tk.END, artista)
                        artistas_agregados.add(artista)

    tk.Button(scrollable_frame, text="🔍 Buscar Top Artistas", command=cargar_artistas,
              bg="#3b82f6", fg="white", relief="flat", cursor="hand2").pack(pady=5)

    # Canciones específicas
    tk.Label(scrollable_frame, text="Canciones específicas (una por línea)",
             font=("Segoe UI", 11), fg="white", bg="#1e1e1e").pack(pady=(10, 0))
    tk.Label(scrollable_frame, text="Ejemplo: Queen - Bohemian Rhapsody", fg="#9ca3af",
             bg="#1e1e1e", font=("Segoe UI", 9)).pack()

    text_canciones = tk.Text(scrollable_frame, height=6, width=70, bg="#2a2a2a", fg="white")
    text_canciones.pack(pady=5, padx=10, fill="x")

    # Formato
    tk.Label(scrollable_frame, text="Formato", font=("Segoe UI", 11),
             fg="white", bg="#1e1e1e").pack(pady=(10, 0))
    formato_var = tk.StringVar(value="mp3")
    frame_formato = tk.Frame(scrollable_frame, bg="#1e1e1e")
    frame_formato.pack()
    for fmt, texto in [("mp3", "MP3"), ("flac", "FLAC"), ("wav", "WAV")]:
        tk.Radiobutton(frame_formato, text=texto, variable=formato_var, value=fmt,
                       bg="#1e1e1e", fg="white", selectcolor="#1e1e1e").pack(side=tk.LEFT, padx=10)

    # Cantidad por artista
    tk.Label(scrollable_frame, text="Canciones por artista", font=("Segoe UI", 11),
             fg="white", bg="#1e1e1e").pack(pady=(10, 0))
    cantidad_var = tk.StringVar(value="3")
    tk.Spinbox(scrollable_frame, from_=1, to=20, textvariable=cantidad_var,
               width=5, bg="#2a2a2a", fg="white", buttonbackground="#3b82f6").pack()

    def iniciar_descarga():
        seleccionados = []
        for idx in lista_artistas.curselection():
            artista = lista_artistas.get(idx)
            if not artista.startswith("==="):
                seleccionados.append(artista)

        canciones = []
        texto = text_canciones.get("1.0", tk.END).strip()
        if texto:
            for linea in texto.split("\n"):
                linea = linea.strip()
                if linea:
                    canciones.append(linea)

        if not seleccionados and not canciones:
            messagebox.showwarning("Sin selección", "Selecciona al menos un artista o ingresa canciones específicas")
            return

        nueva.destroy()
        thread = threading.Thread(target=descargar_ejecutar,
                                  args=(seleccionados, canciones, cantidad_var.get(), formato_var.get()))
        thread.daemon = True
        thread.start()

    tk.Button(scrollable_frame, text="⬇ Descargar", command=iniciar_descarga,
              bg="#22c55e", fg="white", relief="flat", cursor="hand2",
              height=2, width=20, font=("Segoe UI", 11, "bold")).pack(pady=20)

def descargar_ejecutar(artistas, canciones_especificas, cantidad, formato):
    global carpeta_seleccionada, descarga_cancelada

    resultado_texto.delete("1.0", tk.END)
    resultado_texto.insert(tk.END, "Iniciando descargas...\n\n")

    try:
        cantidad = int(cantidad)
    except:
        cantidad = 3

    opciones = {
        "format": "bestaudio/best",
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": formato,
            "preferredquality": "192",
        }],
        "outtmpl": os.path.join(carpeta_seleccionada, "%(uploader)s - %(title)s.%(ext)s"),
    }

    # Canciones específicas
    for cancion in canciones_especificas:
        if descarga_cancelada:
            resultado_texto.insert(tk.END, "\nDescarga cancelada por el usuario.\n")
            break
        try:
            resultado_texto.insert(tk.END, f"Descargando: {cancion}\n")
            ventana.update()
            with yt_dlp.YoutubeDL(opciones) as ydl:
                ydl.extract_info(f"ytsearch:{cancion}", download=True)
            resultado_texto.insert(tk.END, f"✓ {cancion}\n\n")
        except Exception as e:
            resultado_texto.insert(tk.END, f"✗ Error: {cancion} -> {str(e)}\n")
        ventana.update()

    # Artistas
    for artista in artistas:
        if descarga_cancelada:
            resultado_texto.insert(tk.END, "\nDescarga cancelada por el usuario.\n")
            break
        try:
            resultado_texto.insert(tk.END, f"Buscando {cantidad} canciones de {artista}\n")
            ventana.update()
            with yt_dlp.YoutubeDL(opciones) as ydl:
                ydl.extract_info(f"ytsearch{cantidad}:{artista}", download=True)
            resultado_texto.insert(tk.END, f"✓ Descargado: {artista}\n\n")
        except Exception as e:
            resultado_texto.insert(tk.END, f"✗ Error: {artista} -> {str(e)}\n")
        ventana.update()
        time.sleep(1)

    if not descarga_cancelada:
        resultado_texto.insert(tk.END, "\nDescarga completada.\n")
    else:
        resultado_texto.insert(tk.END, "\nDescarga cancelada.\n")

    # Al terminar (cancelado o no), deshabilitar botón cancelar
    boton_cancelar.config(state=tk.DISABLED)
    descarga_cancelada = False

# =========================
# CONSTRUCCIÓN DE LA UI PRINCIPAL
# =========================

ventana = tk.Tk()
ventana.title("Music Downloader")
ventana.geometry("1000x720")
ventana.configure(bg="#121212")
ventana.minsize(900, 650)

# Colores y estilos
COLOR_FONDO = "#121212"
COLOR_FRAME = "#1e1e1e"
COLOR_AZUL = "#3b82f6"
COLOR_VERDE = "#22c55e"
COLOR_NARANJA = "#f59e0b"
COLOR_TEXTO = "#ffffff"
COLOR_SUBTEXTO = "#9ca3af"

style = ttk.Style()
style.theme_use("clam")
style.configure("Vertical.TScrollbar", background="#2a2a2a", troughcolor="#1e1e1e",
                bordercolor="#1e1e1e", arrowcolor="white")

# Header
header = tk.Frame(ventana, bg=COLOR_FRAME, height=100)
header.pack(fill="x")
titulo = tk.Label(header, text="Music Downloader", font=("Segoe UI", 22, "bold"),
                  fg=COLOR_TEXTO, bg=COLOR_FRAME)
titulo.pack(pady=(18, 5))
subtitulo = tk.Label(header, text="Renombra canciones automáticamente y descarga música desde YouTube",
                     font=("Segoe UI", 11), fg=COLOR_SUBTEXTO, bg=COLOR_FRAME)
subtitulo.pack()

# Contenedor principal
contenedor = tk.Frame(ventana, bg=COLOR_FONDO)
contenedor.pack(fill="both", expand=True, padx=20, pady=20)

# Panel izquierdo
panel_izquierdo = tk.Frame(contenedor, bg=COLOR_FRAME, width=280)
panel_izquierdo.pack(side="left", fill="y", padx=(0, 15))
panel_izquierdo.pack_propagate(False)

label_panel = tk.Label(panel_izquierdo, text="Opciones", font=("Segoe UI", 15, "bold"),
                       fg=COLOR_TEXTO, bg=COLOR_FRAME)
label_panel.pack(pady=(20, 15))

boton_seleccionar = tk.Button(panel_izquierdo, text="📁 Seleccionar Carpeta", command=seleccionar_carpeta,
                              bg=COLOR_AZUL, fg="white", activebackground="#2563eb", activeforeground="white",
                              relief="flat", cursor="hand2", font=("Segoe UI", 11, "bold"), height=2)
boton_seleccionar.pack(fill="x", padx=20, pady=10)

ruta_frame = tk.Frame(panel_izquierdo, bg="#181818")
ruta_frame.pack(fill="x", padx=20, pady=10)
ruta_titulo = tk.Label(ruta_frame, text="Carpeta actual", font=("Segoe UI", 10, "bold"),
                       fg=COLOR_SUBTEXTO, bg="#181818")
ruta_titulo.pack(anchor="w", padx=10, pady=(10, 0))
ruta_label = tk.Label(ruta_frame, text="No hay carpeta seleccionada", wraplength=220, justify="left",
                      font=("Segoe UI", 9), fg="white", bg="#181818")
ruta_label.pack(anchor="w", padx=10, pady=(5, 10))

boton_renombrar = tk.Button(panel_izquierdo, text="🎵 Renombrar Canciones", command=renombrar_canciones,
                            state=tk.DISABLED, bg=COLOR_NARANJA, fg="white", activebackground="#d97706",
                            activeforeground="white", relief="flat", cursor="hand2",
                            font=("Segoe UI", 11, "bold"), height=2)
boton_renombrar.pack(fill="x", padx=20, pady=10)

boton_descargar = tk.Button(panel_izquierdo, text="⬇ Descargar Música", command=descargar_musica,
                            state=tk.DISABLED, bg=COLOR_VERDE, fg="white", activebackground="#16a34a",
                            activeforeground="white", relief="flat", cursor="hand2",
                            font=("Segoe UI", 11, "bold"), height=2)
boton_descargar.pack(fill="x", padx=20, pady=10)

# Botón Cancelar Descarga
boton_cancelar = tk.Button(panel_izquierdo, text="❌ Cancelar Descarga", command=cancelar_descarga,
                           state=tk.DISABLED, bg="#dc2626", fg="white", activebackground="#b91c1c",
                           activeforeground="white", relief="flat", cursor="hand2",
                           font=("Segoe UI", 11, "bold"), height=2)
boton_cancelar.pack(fill="x", padx=20, pady=10)

info_frame = tk.Frame(panel_izquierdo, bg="#181818")
info_frame.pack(fill="x", padx=20, pady=20)
info_label = tk.Label(info_frame, text=("• Soporta MP3, WAV, FLAC\n"
                                        "• Descarga automática\n"
                                        "• Renombrado inteligente\n"
                                        "• Integración con MusicBrainz\n"
                                        "• Integración con AcoustID"),
                      justify="left", font=("Segoe UI", 9), fg="#d1d5db", bg="#181818")
info_label.pack(padx=12, pady=12, anchor="w")

# Panel derecho (log)
panel_derecho = tk.Frame(contenedor, bg=COLOR_FRAME)
panel_derecho.pack(side="right", fill="both", expand=True)

label_logs = tk.Label(panel_derecho, text="Actividad", font=("Segoe UI", 15, "bold"),
                      fg=COLOR_TEXTO, bg=COLOR_FRAME)
label_logs.pack(anchor="w", padx=20, pady=(20, 10))

frame_texto = tk.Frame(panel_derecho, bg=COLOR_FRAME)
frame_texto.pack(fill="both", expand=True, padx=20, pady=(0, 20))

resultado_texto = tk.Text(frame_texto, bg="#0f0f0f", fg="#e5e7eb", insertbackground="white",
                          relief="flat", font=("Consolas", 10), wrap="word", padx=15, pady=15)
resultado_texto.pack(side="left", fill="both", expand=True)

scroll_texto = ttk.Scrollbar(frame_texto, orient="vertical", command=resultado_texto.yview)
scroll_texto.pack(side="right", fill="y")
resultado_texto.config(yscrollcommand=scroll_texto.set)

# Mensaje inicial
resultado_texto.insert(tk.END, "Music Downloader iniciado correctamente.\n\n")
resultado_texto.insert(tk.END, "1. Selecciona una carpeta.\n")
resultado_texto.insert(tk.END, "2. Renombra canciones automáticamente.\n")
resultado_texto.insert(tk.END, "3. Descarga música desde YouTube.\n")

ventana.mainloop()