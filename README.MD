# Seats.Aero Scraper

Este proyecto es un web scraper para extraer información de vuelos y tarifas desde el sitio web [seats.aero](https://seats.aero/).

## 📋 Descripción

El scraper automatiza la extracción de información sobre:

- Disponibilidad de vuelos
- Programas de puntos y millas
- Tarifas en efectivo y puntos
- Detalles de vuelos (duración, escalas, clase, etc.)
- Información específica de cada itinerario

## 🚀 Funcionalidades

- Búsqueda automática de vuelos por origen/destino
- Extracción detallada de tarifas (puntos y efectivo)
- Manejo de ventanas modales dinámicas
- Paginación automática
- Filtrado por programas de viajero frecuente permitidos
- Exportación de resultados a JSON
- Subida automática a Google Drive

## 📁 Estructura de Archivos

```
├── scrapper.py           # Script principal del scraper
├── programs.json         # Lista de programas de viajero permitidos
├── destinations.json     # Rutas origen-destino a consultar
├── credentials.json      # Credenciales de Google Drive API
├── token.json           # Token de acceso a Google Drive (generado automáticamente)
├── requirements.txt     # Dependencias de Python
└── README.md            # Este archivo
```

## 🛠️ Requisitos Previos

### 1. Instalar Python

Asegúrate de tener Python 3.7 o superior instalado.

### 2. Instalar Dependencias

```bash
# Instalar todas las dependencias
pip install -r requirements.txt
```

Si no tienes el archivo `requirements.txt`, crea uno con este contenido:

```
selenium>=4.0.0
requests>=2.25.0
google-auth>=2.0.0
google-auth-oauthlib>=0.4.0
google-api-python-client>=2.0.0
```


### 3. Configurar Google Drive API

Para usar la función de subida a Google Drive:

1. Ve a [Google Cloud Console](https://console.cloud.google.com/)
2. Crea un nuevo proyecto o selecciona uno existente
3. Habilita Google Drive API
4. Crea credenciales OAuth 2.0 (Tipo: Aplicación de escritorio)
5. Descarga el archivo `credentials.json` y colócalo en la carpeta del proyecto

## ⚙️ Configuración

### 1. Archivo `destinations.json`

Define las rutas que quieres consultar:

```json
[
    {"origin" : "LHR", "destination" : "DFW"},
    {"origin" : "LHR", "destination" : "LAX"},
    {"origin" : "LHR", "destination" : "ORD"},
    {"origin" : "LHR", "destination" : "PHL"},
    {"origin" : "DFW", "destination" : "LHR"},
    {"origin" : "LAX", "destination" : "LHR"},
    {"origin" : "ORD", "destination" : "LHR"},
    {"origin" : "PHL", "destination" : "LHR"}
]
```

### 2. Archivo `programs.json`

Lista de programas de viajero frecuente permitidos:

```json
[
 "Smiles",
 "Virgin",
 "American",
 "Alaska"
]
```

## 🖥️ Ejecución

### Ejecutar el script:

```bash
python scrapper.py
```

### Durante la ejecución, se solicitará:

1. **Fecha de salida**: En formato `yyyy-mm-dd` (ej: 2025-12-28)
2. **Días adicionales**: `y` para buscar días adicionales, `n` para solo la fecha especificada
3. **Número de días adicionales**: Si seleccionaste `y`, ingresa el número de días

### Ejemplo de ejecución:

```bash
$ python scrapper.py
Departure date in format yyyy-mm-dd: 2025-12-28
Additional days? (y/n): y
Number of additional days: 7
```

## 🔧 Funciones Principales

### `getEntries(url)`

- Navega a la URL proporcionada
- Extrae información básica de la tabla de vuelos
- Aplica filtros según `programs.json`
- Maneja la paginación automática

### `extract_detail_from_row(row_element)`

- Abre el modal de detalles para cada vuelo
- Extrae información detallada:
  - Duración del vuelo
  - Clase de servicio
  - Número de escalas
  - Número de vuelo
  - Precio en puntos
  - Copago en efectivo
  - Programa de lealtad

### `upload_json_to_drive(data, folder_id)`

- Convierte los datos a formato JSON
- Sube el archivo a Google Drive
- Requiere configuración previa de API

## 📊 Estructura de Datos Extraídos

Cada entrada contiene:

```json
{
    "departure_date": "2025-12-28",
    "program": "American Airlines AAdvantage",
    "inputs_from": "New York (JFK)",
    "inputs_to": "Los Angeles (LAX)",
    "duration": "6h 15m",
    "class": "Business",
    "stops": 0,
    "flight_number": "AA100",
    "points_amount": "25000.00",
    "points_program_currency": "American Airlines AAdvantage",
    "cash_copay_amount": "45.50",
    "cash_copay_currency": "USD",
    "points_price_raw": "25,000 points + $45.50 USD",
    "last_updated": "Updated 2 hours ago"
}
```

## ⚠️ Consideraciones Importantes

### Limitaciones

- El scraper depende de la estructura HTML del sitio
- Cambios en el diseño de seats.aero pueden romper el script
- Se recomienda ejecutar durante horas de baja demanda del sitio
- Respeta los términos de servicio del sitio web

### Tasas de Solicitud

- El script incluye pausas para evitar sobrecargar el servidor
- Considera aumentar los tiempos de espera si experimentas bloqueos

### Navegador

- El script usa Firefox como navegador
- Asegúrate de tener Firefox instalado
- El navegador será visible durante la ejecución

## 🐛 Solución de Problemas

### Error: "GeckoDriver not found"

- Verifica que GeckoDriver esté en el PATH
- O coloca el ejecutable en la misma carpeta que el script

### Error: Elementos no encontrados

- El sitio puede haber cambiado su estructura HTML
- Revisa los selectores CSS en el código

### Error: Modal no se cierra

- El script intenta cerrar modales automáticamente
- Si persiste, considera aumentar los tiempos de espera

### Error: Credenciales de Google Drive

- Verifica que `credentials.json` esté en la carpeta correcta
- Elimina `token.json` para forzar nuevo login si es necesario

### Error: "Module not found"

```bash
# Asegúrate de tener instaladas todas las dependencias
pip install -r requirements.txt

# Si no tienes requirements.txt, instala manualmente:
pip install selenium requests google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

## 📝 Notas Legales

- Este scraper es para fines educativos y de demostración
- Respeta los términos de servicio de seats.aero
- No uses para extracción masiva o comercial sin permiso
- Considera usar la API oficial si está disponible

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor:

1. Haz fork del proyecto
2. Crea una rama para tu característica
3. Haz commit de tus cambios
4. Envía un pull request

## 📄 Licencia

Este proyecto es para fines educativos. Úsalo responsablemente.

---

**Nota**: Este README asume que estás usando Windows. Para Linux/macOS, los pasos de instalación de GeckoDriver pueden variar.

**Versión**: 1.0.0
**Última actualización**: $(date)
