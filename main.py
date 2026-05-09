import tkinter as tk
from tkinter import filedialog, messagebox
import subprocess
import requests
import json
import os
import platform
import time
import re
import threading
import yt_dlp

# =========================
# CONFIG
# =========================

API_KEY = "c01dg2976j"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Variable global para almacenar la carpeta seleccionada
carpeta_seleccionada = None

FPCALC_WINDOWS = os.path.join(
    BASE_DIR,
    "fpcalc.exe"
)

HEADERS = {
    "User-Agent": "MusicIdentifier/1.0"
}

# Base de datos de géneros y artistas populares
GENEROS_ARTISTAS = {
    "Rock": ["The Beatles", "Pink Floyd", "Led Zeppelin", "Queen", "The Rolling Stones", "David Bowie", "The Who", "Aerosmith", "AC/DC", "Guns N' Roses"],
    "Metal": ["Metallica", "Black Sabbath", "Iron Maiden", "Slayer", "Pantera", "Megadeth", "Judas Priest", "Deep Purple", "Motorhead", "Slipknot"],
    "Pop": ["Michael Jackson", "The Weeknd", "Billie Eilish", "Taylor Swift", "Ariana Grande", "Ed Sheeran", "Dua Lipa", "Katy Perry", "Lady Gaga", "Britney Spears"],
    "Hip Hop": ["Kendrick Lamar", "Eminem", "Jay-Z", "Tupac", "Biggie Smalls", "Nas", "Dr. Dre", "Lil Wayne", "50 Cent", "Snoop Dogg"],
    "Jazz": ["Miles Davis", "John Coltrane", "Ella Fitzgerald", "Duke Ellington", "Charlie Parker", "Billie Holiday", "Thelonious Monk", "Chet Baker", "Bill Evans", "Herbie Hancock"],
    "Blues": ["B.B. King", "Muddy Waters", "Howlin' Wolf", "Robert Johnson", "John Lee Hooker", "Bessie Smith", "Buddy Guy", "Albert King", "Son House", "Blind Willie McTell"],
    "Country": ["Johnny Cash", "Dolly Parton", "Willie Nelson", "Hank Williams", "George Strait", "Patsy Cline", "Waylon Jennings", "Loretta Lynn", "Garth Brooks", "Shania Twain"],
    "Electronic": ["Daft Punk", "Deadmau5", "Skrillex", "David Guetta", "Avicii", "Calvin Harris", "The Prodigy", "Chemical Brothers", "Tiësto", "Eric Prydz"],
    "R&B": ["Usher", "Bryson Tiller", "Aaliyah", "Boyz II Men", "Usher", "H.E.R.", "SZA", "The Weeknd", "Frank Ocean", "Anderson .Paak"],
    "Latin": ["Bad Bunny", "J Balvin", "Daddy Yankee", "Shakira", "Ricky Martin", "Marc Anthony", "Juan Luis Guerra", "Wisin y Yandel", "Rauw Alejandro", "Myke Towers"],
    "Reggae": ["Bob Marley", "Peter Tosh", "Burning Spear", "Jimmy Cliff", "Gregory Isaacs", "Toots and the Maytals", "Barrington Levy", "Buju Banton", "Chronixx", "Protoje"],
    "Indie": ["Arctic Monkeys", "The Strokes", "Neutral Milk Hotel", "Pavement", "Modest Mouse", "Radiohead", "The Smiths", "Joy Division", "Vampire Weekend", "Mac DeMarco"],
    "Soul": ["Aretha Franklin", "Marvin Gaye", "Sam Cooke", "Otis Redding", "Ray Charles", "Stevie Wonder", "Anita Baker", "Luther Vandross", "Amy Winehouse", "Jill Scott"],
    "Gospel": ["Mahalia Jackson", "James Cleveland", "Kirk Franklin", "CeCe Winans", "Yolanda Adams", "Donnie McClurkin", "BeBe & CeCe Winans", "Tye Tribbett", "Tasha Cobbs Leonard", "Vickie Winans"],
    "Clásica": ["Ludwig van Beethoven", "Wolfgang Amadeus Mozart", "Johann Sebastian Bach", "Frédéric Chopin", "Pyotr Ilyich Tchaikovsky", "Gioachino Rossini", "Giuseppe Verdi", "Richard Wagner", "Antonio Vivaldi", "Edvard Grieg"],
    "Dance": ["Dua Lipa", "The Chainsmokers", "Diplo", "Calvin Harris", "Marshmello", "David Guetta", "Robin Schulz", "Zedd", "Kygo", "Steve Aoki"],
}

# =========================
# FUNCIONES
# =========================

def sanitizar_nombre_archivo(nombre):
    # Reemplazar caracteres inválidos para nombres de archivos en Windows
    nombre = re.sub(r'[<>:"/\\|?*]', '', nombre)
    # Limitar longitud si es necesario (Windows tiene límite de 255 caracteres)
    return nombre[:255].strip()

def obtener_fpcalc():
    sistema = platform.system()

    if sistema == "Windows":
        return FPCALC_WINDOWS

    return "fpcalc"


def generar_fingerprint(archivo):
    fpcalc = obtener_fpcalc()

    comando = [
        fpcalc,
        "-json",
        archivo
    ]

    resultado = subprocess.run(
        comando,
        capture_output=True,
        text=True
    )

    if resultado.returncode != 0:
        raise Exception(resultado.stderr)

    datos = json.loads(resultado.stdout)

    duration = int(datos["duration"])
    fingerprint = datos["fingerprint"]

    if duration <= 0:
        raise Exception("Duración inválida")

    if not fingerprint:
        raise Exception("Fingerprint vacío")

    return duration, fingerprint


def buscar_acoustid(archivo):
    duration, fingerprint = generar_fingerprint(archivo)

    url = "https://api.acoustid.org/v2/lookup"

    parametros = {
        "client": API_KEY,
        "duration": duration,
        "fingerprint": fingerprint,
        "meta": "recordings"
    }

    respuesta = requests.get(
        url,
        params=parametros,
        headers=HEADERS
    )

    datos = respuesta.json()

    if datos["status"] != "ok":
        raise Exception("Error en AcoustID")

    resultados = datos.get("results", [])

    if not resultados:
        return None

    mejor = resultados[0]

    score = mejor.get("score", 0)

    recordings = mejor.get("recordings", [])

    if not recordings:
        return {
            "score": score,
            "recording_id": None
        }

    recording_id = recordings[0]["id"]

    return {
        "score": score,
        "recording_id": recording_id
    }


def buscar_musicbrainz(recording_id):
    url = f"https://musicbrainz.org/ws/2/recording/{recording_id}"

    parametros = {
        "fmt": "json",
        "inc": "artists+releases"
    }

    respuesta = requests.get(
        url,
        params=parametros,
        headers=HEADERS
    )

    datos = respuesta.json()

    titulo = datos.get(
        "title",
        "Desconocido"
    )

    duracion_ms = datos.get(
        "length",
        0
    )

    duracion_seg = int(duracion_ms / 1000)

    artistas_data = datos.get(
        "artist-credit",
        []
    )

    artistas = []

    for artista in artistas_data:

        if isinstance(artista, dict):

            nombre = artista.get(
                "name",
                ""
            )

            if nombre:
                artistas.append(nombre)

    artistas_texto = ", ".join(artistas)

    return {
        "titulo": titulo,
        "artistas": artistas_texto,
        "duracion": duracion_seg
    }


def seleccionar_carpeta():
    global carpeta_seleccionada
    
    carpeta = filedialog.askdirectory(
        title="Seleccionar carpeta con canciones"
    )

    if not carpeta:
        return
    
    carpeta_seleccionada = carpeta
    
    # Actualizar el label con la ruta actual
    ruta_label.config(text=f"Carpeta seleccionada: {carpeta}")
    
    # Habilitar botones
    boton_renombrar.config(state=tk.NORMAL)
    boton_descargar.config(state=tk.NORMAL)
    
    # Limpiar resultados anteriores
    resultado_texto.delete("1.0", tk.END)
    resultado_texto.insert(tk.END, "Carpeta seleccionada. Usa los botones para renombrar o descargar música.\n")


def renombrar_canciones():
    global carpeta_seleccionada
    
    if not carpeta_seleccionada:
        messagebox.showerror("Error", "No hay carpeta seleccionada")
        return
    
    carpeta = carpeta_seleccionada
    
    resultado_texto.delete("1.0", tk.END)
    resultado_texto.insert(tk.END, "Analizando canciones en la carpeta...\n")
    
    # Extensiones de audio soportadas
    extensiones_audio = ('.mp3', '.wav', '.flac', '.m4a', '.ogg')
    
    # Obtener lista de archivos de audio en la carpeta
    archivos_audio = [
        os.path.join(carpeta, f) for f in os.listdir(carpeta)
        if os.path.isfile(os.path.join(carpeta, f)) and f.lower().endswith(extensiones_audio)
    ]
    
    if not archivos_audio:
        resultado_texto.insert(tk.END, "No se encontraron archivos de audio en la carpeta seleccionada.\n")
        return
    
    resultados = []
    
    for archivo in archivos_audio:
        try:
            resultado = buscar_acoustid(archivo)
            
            if not resultado:
                resultados.append({
                    "archivo_original": os.path.basename(archivo),
                    "archivo_renombrado": "No renombrado (sin coincidencia)",
                    "titulo": "No se encontró coincidencia",
                    "artistas": "",
                    "duracion": ""
                })
                continue
            
            recording_id = resultado["recording_id"]
            score = resultado["score"]
            
            if not recording_id:
                resultados.append({
                    "archivo_original": os.path.basename(archivo),
                    "archivo_renombrado": "No renombrado (sin metadata)",
                    "titulo": "Coincidencia encontrada pero sin metadata",
                    "artistas": "",
                    "duracion": ""
                })
                continue
            
            metadata = buscar_musicbrainz(recording_id)
            
            # Renombrar archivo
            nombre_base, extension = os.path.splitext(os.path.basename(archivo))
            nuevo_nombre = f"{metadata['titulo']} - {metadata['artistas']}{extension}"
            nuevo_nombre = sanitizar_nombre_archivo(nuevo_nombre)
            nuevo_path = os.path.join(carpeta, nuevo_nombre)
            
            # Evitar conflictos de nombres
            contador = 1
            while os.path.exists(nuevo_path):
                nuevo_nombre_sin_ext = os.path.splitext(nuevo_nombre)[0]
                nuevo_nombre = f"{nuevo_nombre_sin_ext} ({contador}){extension}"
                nuevo_path = os.path.join(carpeta, nuevo_nombre)
                contador += 1
            
            try:
                os.rename(archivo, nuevo_path)
                archivo_renombrado = nuevo_nombre
            except Exception as e:
                archivo_renombrado = f"Error al renombrar: {str(e)}"
            
            resultados.append({
                "archivo_original": os.path.basename(archivo),
                "archivo_renombrado": archivo_renombrado,
                "titulo": metadata['titulo'],
                "artistas": metadata['artistas'],
                "duracion": f"{metadata['duracion']} segundos"
            })
            
            # Rate limit: no más de 3 canciones por segundo
            time.sleep(1/3)
        
        except Exception as e:
            resultados.append({
                "archivo_original": os.path.basename(archivo),
                "archivo_renombrado": "No renombrado (error)",
                "titulo": f"Error: {str(e)}",
                "artistas": "",
                "duracion": ""
            })
    
    # Mostrar resultados
    resultado_texto.delete("1.0", tk.END)
    resultado_texto.insert(tk.END, f"Se analizaron {len(archivos_audio)} archivos.\n\n")
    for res in resultados:
        resultado_texto.insert(tk.END, f"Archivo original: {res['archivo_original']}\n")
        resultado_texto.insert(tk.END, f"Archivo renombrado: {res['archivo_renombrado']}\n")
        resultado_texto.insert(tk.END, f"Título: {res['titulo']}\n")
        if res['artistas']:
            resultado_texto.insert(tk.END, f"Artista(s): {res['artistas']}\n")
        if res['duracion']:
            resultado_texto.insert(tk.END, f"Duración: {res['duracion']}\n")
        resultado_texto.insert(tk.END, "\n")


def descargar_musica_thread():
    """Ejecutar descarga de música en thread para no bloquear la UI"""
    global carpeta_seleccionada

    if not carpeta_seleccionada:
        messagebox.showerror("Error", "No hay carpeta seleccionada")
        return

    # Pedir información al usuario
    ventana_descarga = tk.Toplevel(ventana)
    ventana_descarga.title("Descargar Música")
    ventana_descarga.geometry("700x800")
    ventana_descarga.resizable(False, False)

    # Título
    titulo_ventana = tk.Label(
        ventana_descarga,
        text="Descargar Música de YouTube",
        font=("Arial", 14, "bold")
    )
    titulo_ventana.pack(pady=15)

    # Frame para género
    frame_genero = tk.Frame(ventana_descarga)
    frame_genero.pack(pady=10, padx=10, fill=tk.X)

    label_genero = tk.Label(
        frame_genero,
        text="1. Selecciona Géneros:",
        font=("Arial", 11, "bold")
    )
    label_genero.pack(anchor=tk.W)

    # Canvas con scrollbar para géneros
    canvas_generos = tk.Canvas(frame_genero, height=80)
    scrollbar_generos = tk.Scrollbar(frame_genero, orient="vertical", command=canvas_generos.yview)
    scrollable_frame_generos = tk.Frame(canvas_generos)

    scrollable_frame_generos.bind(
        "<Configure>",
        lambda e: canvas_generos.configure(scrollregion=canvas_generos.bbox("all"))
    )

    canvas_generos.create_window((0, 0), window=scrollable_frame_generos, anchor="nw")
    canvas_generos.configure(yscrollcommand=scrollbar_generos.set)

    canvas_generos.pack(side="left", fill="both", expand=True)
    scrollbar_generos.pack(side="right", fill="y")

    # Variables para checkboxes de géneros
    generos_vars = {}
    generos_checkboxes = {}

    # Crear checkboxes para géneros
    row = 0
    col = 0
    for genero in GENEROS_ARTISTAS.keys():
        generos_vars[genero] = tk.BooleanVar()
        checkbox = tk.Checkbutton(
            scrollable_frame_generos,
            text=genero,
            variable=generos_vars[genero],
            font=("Arial", 9)
        )
        checkbox.grid(row=row, column=col, sticky="w", padx=5, pady=2)
        generos_checkboxes[genero] = checkbox

        col += 1
        if col > 2:  # 3 columnas
            col = 0
            row += 1

    # Frame para artistas seleccionados
    frame_artistas_seleccionados = tk.Frame(ventana_descarga)
    frame_artistas_seleccionados.pack(pady=10, padx=10, fill=tk.BOTH)

    label_artistas_seleccionados = tk.Label(
        frame_artistas_seleccionados,
        text="2. Artistas Seleccionados:",
        font=("Arial", 11, "bold")
    )
    label_artistas_seleccionados.pack(anchor=tk.W)

    # Listbox para artistas seleccionados
    listbox_artistas_seleccionados = tk.Listbox(
        frame_artistas_seleccionados,
        height=8,
        font=("Arial", 10),
        bg="#e8f5e8"
    )
    listbox_artistas_seleccionados.pack(fill=tk.BOTH, expand=True, pady=5)

    scrollbar_artistas_sel = tk.Scrollbar(frame_artistas_seleccionados, command=listbox_artistas_seleccionados.yview)
    scrollbar_artistas_sel.pack(side=tk.RIGHT, fill=tk.Y)
    listbox_artistas_seleccionados.config(yscrollcommand=scrollbar_artistas_sel.set)

    # Botón para agregar artistas de géneros seleccionados
    def agregar_artistas_de_generos():
        listbox_artistas_seleccionados.delete(0, tk.END)
        artistas_agregados = set()

        for genero, var in generos_vars.items():
            if var.get():
                artistas = GENEROS_ARTISTAS[genero]
                for artista in artistas:
                    if artista not in artistas_agregados:
                        listbox_artistas_seleccionados.insert(tk.END, artista)
                        artistas_agregados.add(artista)

    boton_agregar_artistas = tk.Button(
        frame_artistas_seleccionados,
        text="Agregar Artistas de Géneros Seleccionados",
        command=agregar_artistas_de_generos,
        bg="#2196F3",
        fg="white",
        font=("Arial", 9)
    )
    boton_agregar_artistas.pack(pady=5)

    # Frame para búsqueda adicional
    frame_busqueda_adicional = tk.Frame(ventana_descarga)
    frame_busqueda_adicional.pack(pady=10, padx=10, fill=tk.X)

    label_busqueda_adicional = tk.Label(
        frame_busqueda_adicional,
        text="3. Agregar Artista Específico:",
        font=("Arial", 11, "bold")
    )
    label_busqueda_adicional.pack(anchor=tk.W)

    entry_artista_adicional = tk.Entry(
        frame_busqueda_adicional,
        width=40,
        font=("Arial", 10)
    )
    entry_artista_adicional.pack(fill=tk.X, pady=5)

    def agregar_artista_especifico():
        artista = entry_artista_adicional.get().strip()
        if artista and artista not in [listbox_artistas_seleccionados.get(i) for i in range(listbox_artistas_seleccionados.size())]:
            listbox_artistas_seleccionados.insert(tk.END, artista)
            entry_artista_adicional.delete(0, tk.END)

    boton_agregar_especifico = tk.Button(
        frame_busqueda_adicional,
        text="Agregar Artista",
        command=agregar_artista_especifico,
        bg="#FF9800",
        fg="white",
        font=("Arial", 9)
    )
    boton_agregar_especifico.pack(pady=5)

    # Frame para canciones específicas
    frame_canciones_especificas = tk.Frame(ventana_descarga)
    frame_canciones_especificas.pack(pady=10, padx=10, fill=tk.X)

    label_canciones_especificas = tk.Label(
        frame_canciones_especificas,
        text="4. Canciones Específicas (opcional):",
        font=("Arial", 11, "bold")
    )
    label_canciones_especificas.pack(anchor=tk.W)

    label_ejemplo = tk.Label(
        frame_canciones_especificas,
        text="Ej: 'The Beatles - Yesterday', 'Queen - Bohemian Rhapsody'",
        font=("Arial", 8),
        fg="#666"
    )
    label_ejemplo.pack(anchor=tk.W)

    text_canciones_especificas = tk.Text(
        frame_canciones_especificas,
        height=4,
        font=("Arial", 9),
        bg="#fff9e6"
    )
    text_canciones_especificas.pack(fill=tk.X, pady=5)

    # Frame para cantidad
    frame_cantidad = tk.Frame(ventana_descarga)
    frame_cantidad.pack(pady=10, padx=10, fill=tk.X)

    label_cantidad = tk.Label(
        frame_cantidad,
        text="5. Canciones por Artista:",
        font=("Arial", 11, "bold")
    )
    label_cantidad.pack(anchor=tk.W)

    cantidad_var = tk.StringVar(value="3")
    spin_cantidad = tk.Spinbox(
        frame_cantidad,
        from_=1,
        to=20,
        textvariable=cantidad_var,
        width=10,
        font=("Arial", 10)
    )
    spin_cantidad.pack(anchor=tk.W, pady=5)

    # Frame para formato
    frame_formato = tk.Frame(ventana_descarga)
    frame_formato.pack(pady=10, padx=10, fill=tk.X)

    label_formato = tk.Label(
        frame_formato,
        text="6. Formato de Descarga:",
        font=("Arial", 11, "bold")
    )
    label_formato.pack(anchor=tk.W)

    formato_var = tk.StringVar(value="flac")

    radio_wav = tk.Radiobutton(
        frame_formato,
        text="WAV - Mejor calidad (sin compresión)",
        variable=formato_var,
        value="wav",
        font=("Arial", 10)
    )
    radio_wav.pack(anchor=tk.W, pady=2)

    radio_flac = tk.Radiobutton(
        frame_formato,
        text="FLAC - Comprimido sin pérdida (recomendado)",
        variable=formato_var,
        value="flac",
        font=("Arial", 10)
    )
    radio_flac.pack(anchor=tk.W, pady=2)

    radio_mp3 = tk.Radiobutton(
        frame_formato,
        text="MP3 - Comprimido con pérdida (más pequeño)",
        variable=formato_var,
        value="mp3",
        font=("Arial", 10)
    )
    radio_mp3.pack(anchor=tk.W, pady=2)

    def iniciar_descarga():
        # Obtener artistas seleccionados
        artistas_seleccionados = []
        for i in range(listbox_artistas_seleccionados.size()):
            artistas_seleccionados.append(listbox_artistas_seleccionados.get(i))

        # Obtener canciones específicas
        canciones_especificas = []
        texto_canciones = text_canciones_especificas.get("1.0", tk.END).strip()
        if texto_canciones:
            for linea in texto_canciones.split('\n'):
                linea = linea.strip()
                if linea:
                    canciones_especificas.append(linea)

        cantidad = spin_cantidad.get()
        formato = formato_var.get()

        if not artistas_seleccionados and not canciones_especificas:
            messagebox.showerror("Error", "Por favor selecciona al menos un artista o agrega canciones específicas")
            return

        ventana_descarga.destroy()

        # Ejecutar descarga en thread
        thread = threading.Thread(
            target=descargar_musica_ejecutar,
            args=(artistas_seleccionados, canciones_especificas, cantidad, formato)
        )
        thread.daemon = True
        thread.start()

    boton_descargar_ok = tk.Button(
        ventana_descarga,
        text="Descargar Música",
        command=iniciar_descarga,
        height=2,
        width=25,
        bg="#4CAF50",
        fg="white",
        font=("Arial", 11, "bold")
    )
    boton_descargar_ok.pack(pady=15)


def descargar_musica_ejecutar(artistas_seleccionados, canciones_especificas, cantidad, formato):
    """Descargar música desde YouTube usando yt-dlp con múltiples artistas y canciones específicas"""
    global carpeta_seleccionada

    resultado_texto.delete("1.0", tk.END)
    resultado_texto.insert(tk.END, f"Descargando música...\n")
    resultado_texto.insert(tk.END, f"Artistas seleccionados: {len(artistas_seleccionados)}\n")
    resultado_texto.insert(tk.END, f"Canciones específicas: {len(canciones_especificas)}\n")
    resultado_texto.insert(tk.END, f"Canciones por artista: {cantidad}\n")
    resultado_texto.insert(tk.END, f"Formato: {formato.upper()}\n")
    resultado_texto.insert(tk.END, "=" * 50 + "\n\n")
    ventana.update()

    try:
        cantidad = int(cantidad)
    except:
        cantidad = 3

    total_descargas = 0

    # Configurar opciones de descarga
    opciones_audio = {
        "format": "bestaudio/best",
        "postprocessors": [],
        "quiet": False,
        "no_warnings": False,
        "outtmpl": os.path.join(carpeta_seleccionada, "%(uploader)s - %(title)s.%(ext)s"),
        "socket_timeout": 30,
    }

    # Configurar post-procesamiento según el formato
    if formato == "wav":
        opciones_audio["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "wav",
            "preferredquality": "192",
        }]
    elif formato == "flac":
        opciones_audio["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "flac",
            "preferredquality": "192",
        }]
    elif formato == "mp3":
        opciones_audio["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }]

    # Descargar canciones específicas primero
    if canciones_especificas:
        resultado_texto.insert(tk.END, f"Descargando {len(canciones_especificas)} canciones específicas...\n")
        ventana.update()

        for cancion in canciones_especificas:
            try:
                resultado_texto.insert(tk.END, f"Buscando: {cancion}\n")
                ventana.update()

                with yt_dlp.YoutubeDL(opciones_audio) as ydl:
                    info = ydl.extract_info(f"ytsearch:{cancion}", download=True)

                total_descargas += 1
                resultado_texto.insert(tk.END, f"✓ {cancion}\n")

            except Exception as e:
                resultado_texto.insert(tk.END, f"✗ Error con '{cancion}': {str(e)[:50]}...\n")

            time.sleep(1)  # Rate limit

    # Descargar música de artistas seleccionados
    if artistas_seleccionados:
        resultado_texto.insert(tk.END, f"\nDescargando música de {len(artistas_seleccionados)} artistas...\n")
        ventana.update()

        for artista in artistas_seleccionados:
            try:
                resultado_texto.insert(tk.END, f"\nBuscando {cantidad} canciones de: {artista}\n")
                ventana.update()

                url_busqueda = f"ytsearch{cantidad}:{artista}"

                with yt_dlp.YoutubeDL(opciones_audio) as ydl:
                    info = ydl.extract_info(url_busqueda, download=True)

                total_descargas += cantidad
                resultado_texto.insert(tk.END, f"✓ {cantidad} canciones de {artista}\n")

            except Exception as e:
                resultado_texto.insert(tk.END, f"✗ Error con '{artista}': {str(e)[:50]}...\n")

            time.sleep(1)  # Rate limit

    resultado_texto.insert(tk.END, f"\n{'='*50}\n")
    resultado_texto.insert(tk.END, f"✓ Descarga completada!\n")
    resultado_texto.insert(tk.END, f"Total de archivos descargados: {total_descargas}\n")
    resultado_texto.insert(tk.END, f"Ubicación: {carpeta_seleccionada}\n")
    resultado_texto.insert(tk.END, f"Formato: {formato.upper()}\n")

    ventana.update()


def descargar_musica():
    """Iniciar descarga de música"""
    thread = threading.Thread(target=descargar_musica_thread)
    thread.daemon = True
    thread.start()


# =========================
# UI
# =========================

ventana = tk.Tk()

ventana.title("Music Downloader")

ventana.geometry("800x600")

# Título
titulo = tk.Label(
    ventana,
    text="Gestor de Descargas y Renombrado de Música",
    font=("Arial", 18, "bold")
)
titulo.pack(pady=15)

# Frame para botón de seleccionar
frame_seleccionar = tk.Frame(ventana)
frame_seleccionar.pack(pady=10)

boton_seleccionar = tk.Button(
    frame_seleccionar,
    text="Seleccionar Carpeta",
    command=seleccionar_carpeta,
    height=2,
    width=20,
    bg="#2196F3",
    fg="white",
    font=("Arial", 11)
)
boton_seleccionar.pack()

# Label para mostrar la ruta actual
ruta_label = tk.Label(
    ventana,
    text="No hay carpeta seleccionada",
    font=("Arial", 11),
    fg="#555555"
)
ruta_label.pack(pady=10)

# Frame para botones de acción
frame_acciones = tk.Frame(ventana)
frame_acciones.pack(pady=15)

# Botón para renombrar
boton_renombrar = tk.Button(
    frame_acciones,
    text="Renombrar Canciones",
    command=renombrar_canciones,
    height=2,
    width=20,
    bg="#FF9800",
    fg="white",
    font=("Arial", 11),
    state=tk.DISABLED
)
boton_renombrar.pack(side=tk.LEFT, padx=10)

# Botón para descargar
boton_descargar = tk.Button(
    frame_acciones,
    text="Descargar Música",
    command=descargar_musica,
    height=2,
    width=20,
    bg="#4CAF50",
    fg="white",
    font=("Arial", 11),
    state=tk.DISABLED
)
boton_descargar.pack(side=tk.LEFT, padx=10)

# Área de texto para resultados
resultado_texto = tk.Text(
    ventana,
    width=95,
    height=20,
    font=("Courier", 9)
)

resultado_texto.pack(pady=10, padx=5)

# Scrollbar para el texto
scrollbar = tk.Scrollbar(resultado_texto)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
resultado_texto.config(yscrollcommand=scrollbar.set)
scrollbar.config(command=resultado_texto.yview)

ventana.mainloop()