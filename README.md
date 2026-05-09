# Music Downloader - Gestor de Descargas y Renombrado de Música

Una aplicación completa para descargar, identificar y renombrar canciones automáticamente.

## Características

✨ **3 funcionalidades principales:**

1. **Seleccionar Carpeta**: Elige la carpeta donde trabajarás
   - Muestra visualmente la ruta seleccionada
   - Habilita los botones de acción una vez seleccionada

2. **Renombrar Canciones** (Botón naranja)
   - Identifica automáticamente canciones usando AcoustID + MusicBrainz
   - Renombra archivos con formato: "Título - Artista"
   - Soporta formatos: MP3, WAV, FLAC, M4A, OGG

3. **Descargar Música** (Botón verde)
   - Descarga música de YouTube basada en género o artista
   - Formatos disponibles:
     - **WAV**: Mejor calidad, sin compresión
     - **FLAC**: Comprimido sin pérdida
     - **MP3**: Comprimido con pérdida (más pequeño)
   - Puedes descargar múltiples canciones a la vez

## Requisitos

- Python 3.8+
- FFmpeg (para conversión de audio)
- Conexión a Internet

## Instalación y Ejecución

### Opción 1: Script automático (Recomendado en Linux/Mac)
```bash
./run.sh
```

## Cómo usar

### 1️⃣ Seleccionar Carpeta
- Click en **"Seleccionar Carpeta"**
- Elige la carpeta donde están tus canciones o donde deseas descargar
- Verás la ruta en la pantalla

### 2️⃣ Renombrar Canciones
- Asegúrate de haber seleccionado una carpeta
- Click en **"Renombrar Canciones"**
- La aplicación identificará cada canción y la renombrará automáticamente
- Verás el progreso y los resultados

### 3️⃣ Descargar Música (Múltiple selección)

#### **Paso a paso mejorado:**

1. **Selecciona Géneros** (Checkboxes múltiples)
   - Marca uno o varios géneros que te gusten
   - Puedes seleccionar Rock, Metal, Pop, Hip Hop, etc. al mismo tiempo

2. **Agrega Artistas Seleccionados**
   - Click en "Agregar Artistas de Géneros Seleccionados"
   - Se mostrarán todos los artistas populares de los géneros marcados
   - Puedes tener artistas de diferentes géneros en una sola descarga

3. **Agrega Artistas Específicos** (Opcional)
   - Escribe el nombre de un artista que no esté en la lista
   - Click en "Agregar Artista" para incluirlo

4. **Canciones Específicas** (Opcional)
   - Agrega canciones concretas que quieras descargar
   - Formato: "Artista - Canción"
   - Ejemplo:
     ```
     The Beatles - Yesterday
     Queen - Bohemian Rhapsody
     Michael Jackson - Billie Jean
     ```

5. **Canciones por Artista**
   - Elige cuántas canciones descargar de cada artista (1-20)
   - Recomendado: 3-5 para empezar

6. **Formato de Descarga**
   - **FLAC**: Recomendado - Comprimido sin pérdida
   - **WAV**: Mejor calidad (sin compresión)
   - **MP3**: Comprimido (más pequeño)

7. **Descargar**
   - Los archivos se guardarán con formato: `Artista - Canción.ext`
   - Ejemplo: `The Beatles - Yesterday.flac`

#### **Ejemplo de uso:**
- Selecciona géneros: Rock, Pop, Jazz
- Agrega artistas específicos: "Arctic Monkeys", "Tame Impala"
- Canciones específicas: "Radiohead - Creep", "Pink Floyd - Comfortably Numb"
- Descarga 3 canciones por artista
- Formato: FLAC

**Resultado:** Descargarás música de múltiples géneros y artistas en una sola operación.

#### **Géneros disponibles:**
Rock, Metal, Pop, Hip Hop, Jazz, Blues, Country, Electronic, R&B, Latin, Reggae, Indie, Soul, Gospel, Clásica, Dance

## Estructura del Proyecto

```
MusicDownloader/
├── main.py                 # Aplicación principal
├── requirements.txt        # Dependencias Python
├── run.sh                  # Script de ejecución
├── venv/                   # Entorno virtual Python
├── Capturas/              # Carpeta para capturas de pantalla
├── PistasOriginales/      # Carpeta para canciones originales
└── README.md              # Este archivo
```

## Dependencias instaladas

- **yt-dlp**: Descarga de música desde YouTube
- **requests**: Peticiones HTTP a APIs
- **tkinter**: Interfaz gráfica (incluido en Python)

## Solución de problemas

### ❌ "Error: ffmpeg no encontrado"
```bash
# Linux (Arch)
sudo pacman -S ffmpeg

# Linux (Debian/Ubuntu)
sudo apt-get install ffmpeg

# Mac
brew install ffmpeg

# Windows
# Descarga desde: https://ffmpeg.org/download.html
```

### ❌ "Error en AcoustID"
- Verifica tu conexión a Internet
- Algunos archivos de audio pueden no ser identificables

### ❌ "Error al descargar música"
- Comprueba tu conexión a Internet
- Intenta con un género/artista diferente
- Algunos videos pueden no estar disponibles

## Notas

- La primera ejecución tarda un poco más (compilación de FFmpeg)
- El renombrado respeta los archivos existentes (no sobrescribe)
- Las descargas se guardan en alta calidad
- Asegúrate de respetar los derechos de autor al descargar música

## Licencia

Uso personal únicamente

---

**¡Disfruta organizando tu biblioteca de música!** 🎵
