# Parámetros del Endpoint CDR

Endpoint: `GET /api/v2/cdr`

## Parámetros de Query

| Parámetro | Ejemplo | Tipo | Descripción |
|---|---|---|---|
| `extensions` | `100` o `100,200` | string | Filtra por source/destination. Con `call_history=yes` permite 2 números máximo. |
| `calltype` | `1,2,3,4` | string | 1=Internal, 2=Incoming, 3=Outgoing, 4=Transit |
| `start_date` | `2025-01-01` | string/int | Fecha inicio (YYYY-MM-DD o timestamp UNIX) |
| `end_date` | `2025-10-30` | string/int | Fecha fin |
| `limit` | `100` o `0,10` | string/int | Límite de filas. `0,10` = paginación DataTables. `all=true` = todo. |
| `page` | `1` | int | Página (solo con limit clásico) |
| `order_by` | `calldate` | string | Campo de ordenamiento |
| `order_type` | `desc` | string | `asc` o `desc` |
| `search` | `answered` | string | Búsqueda genérica |
| `search_fields` | `disposition,source,destination` | string | Campos donde buscar |
| `call_history` | `yes` | string | Historial bidireccional entre 2 extensiones |
| `all` | `true` | boolean | Devuelve todos los registros (¡cuidado!) |

## Notas críticas

- Si no se pasa `start_date` y `end_date`, el API filtra solo el mes actual (últimos 30 días).
- `all=true` desactiva paginación. Usar con precaución en datasets grandes.
- La búsqueda es case-insensitive.
- `disposition` puede ser: `ANSWERED`, `NO ANSWER`, `BUSY`, `FAILED`, `CONGESTION`, etc.
- Llamadas `NO ANSWER` ligadas a otra con `ANSWERED` en el mismo `linkedid` se muestran como "Answered Elsewhere".

## Ejemplos de consultas útiles

### Llamadas del día de hoy
```
start_date=2025-05-13&end_date=2025-05-13&limit=500&order_by=calldate&order_type=desc
```

### Llamadas perdidas (NO ANSWER) últimos 7 días
```
start_date=2025-05-06&end_date=2025-05-13&search=NO%20ANSWER&search_fields=disposition&limit=all=true
```

### Historial entre dos extensiones
```
extensions=100,200&call_history=yes&limit=100
```

### Llamadas entrantes de un número específico
```
start_date=2025-05-01&end_date=2025-05-13&calltype=2&search=50587669536&search_fields=source&limit=200
```

## Campos de respuesta CDR

```json
{
  "cdr_id": 544,
  "calldate_ts": 1761695217,
  "calldate": "2025-10-28 23:46:57",
  "source": "4722571902",
  "destination": "101",
  "duration": 11,
  "billsec": 9,
  "disposition": "ANSWERED",
  "calltype": "2",
  "tenant": "vitalpbx",
  "recording_url": "...",
  "vm_files": []
}
```

- `duration`: Duración total en segundos
- `billsec`: Tiempo facturable (desde que contestaron)
- `calltype`: 1=Internal, 2=Incoming, 3=Outgoing, 4=Transit
- `disposition`: Estado final de la llamada
