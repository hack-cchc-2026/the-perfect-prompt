# Elegir la base de datos en la nube

Type: grilling
Label: wayfinder:grilling
Status: open

## Question

¿Qué base de datos en la nube usamos en P1, y cómo convive con la demo sin red?

Ya está decidido que P0 usa SQLite y P1 pasa a la nube. Por cerrar:

1. Proveedor y quién crea la cuenta. La clave va solo en `.env`.
2. Si SQLite se mantiene como respaldo, activado por configuración. "Respaldo de la demo sin red" exige recorrer el caso sin conexión.
3. Si se traspasan los análisis guardados en SQLite o se parte con la base vacía.
