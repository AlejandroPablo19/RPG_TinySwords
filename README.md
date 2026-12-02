# RPG 2D - Tiny Swords + Tiled

Prototipo inicial en Python + Pygame con los sprites originales de Tiny Swords y el mapa `camp.tmx` creado en Tiled.

## Requisitos
- Python 3.13 recomendado para compatibilidad amplia con Pygame.
- VS Code con la extensión Python.
- Tiled (solo si quieres editar el mapa).

## Instalación (PowerShell, desde la carpeta del proyecto)
```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python src/main.py
```

Si tu entorno `.venv` ya existe y usa una versión compatible de Python, puedes activarlo en lugar de crearlo otra vez.

## Controles
- WASD o flechas: movimiento.
- Espacio: animación de ataque.
- F: disparar una flecha hacia la dirección en la que mira el jugador.
- H: curarse con la animación `Heal_Effect`.
- J: defenderse; K: segundo ataque.
- M: simular muerte; R: revivir después de morir o repetir la misión desde la pausa.
- Esc: abrir/cerrar el menú de pausa; también puedes usar sus botones para volver, repetir la misión o salir.
- F5: guardar posición en `saves/save.json`.
- Los efectos de sonido de ataques, defensa, muerte, curación y arco se reproducen con su acción; el sonido de impacto de la flecha se oye al golpear a un enemigo.
- Los pasos del jugador y los enemigos suenan mientras se desplazan. El sonido de reaparición se reproduce al iniciar la partida y al revivir con R.
- Los ataques cuerpo a cuerpo del jugador y de los enemigos hacen daño al llegar al fotograma de impacto; los enemigos alternan entre los ataques 1 y 2.
- El HUD muestra tres vidas, un reloj de 3:25, puntaje, muertes, enemigos derrotados y barras de agua y energía. Cada ataque cuerpo a cuerpo o disparo consume 10 puntos de energía; la energía se recupera a razón de 8 puntos por segundo cuando no se ataca. Curarse con H consume agua a razón de 15 puntos por segundo y restaura 18 puntos de salud por segundo; no se puede curar sin agua.
- Al morir se pierde una vida; R permite revivir mientras queden vidas. Esc abre el tablero de pausa con estadísticas y botones para continuar, repetir la misión o salir. Cada enemigo derrotado suma 250 puntos; derrotarlos a todos gana la partida, y agotar el tiempo o las vidas la termina.

## Mapa de Tiled
El mapa se encuentra en `assets/maps/camp.tmx`. El archivo que compartiste hace referencia al tileset `../tilesets/Tilemap_color1.tsx`; se agregó ese archivo TSX y se configuró para usar `assets/tilesets/Tilemap_color1.png` del paquete Tiny Swords. El mapa tiene 30 columnas y 20 filas, con tiles de 32 x 32 px, por lo que mide 960 x 640 px.

Si abres el mapa en Tiled, conserva el archivo `.tmx` dentro de `assets/maps/` y el tileset `.tsx` dentro de `assets/tilesets/` para que la ruta relativa siga funcionando.

### Rutas de patrulla y configuración de enemigos
Los enemigos se crean desde la capa de objetos `Rutas_Patrulla`; su posición inicial es el primer vértice de cada polilínea. Dibuja las rutas como objetos de tipo **Polyline** y añade las siguientes propiedades personalizadas al objeto:

- `patrol_type`: `segment`, `waypoints` o `state_machine`.
- `unit_type`: `red` o `black`.
- `speed`: velocidad de patrulla en píxeles por segundo.
- `segment`: exactamente dos puntos alineados horizontal o verticalmente; `axis` debe indicar `horizontal` o `vertical`. La distancia entre los vértices define el largo configurable del recorrido.
- `waypoints`: tres o más puntos; el enemigo invierte el recorrido al alcanzar cada extremo.
- Los tres tipos necesitan también `chase_speed`, `detection_radius` y `lose_radius`: los enemigos patrullan según su tipo, pero todos persiguen y atacan al detectar al jugador. El radio de pérdida debe superar al de detección y la velocidad de persecución debe superar a la de patrulla.
- `state_machine`: tres o más puntos; usa los mismos tres estados (`PATROL`, `CHASE`, `RETURN`) que el resto de rutas.

Las rutas de ejemplo para los tres tipos ya están dibujadas en `camp.tmx`. Al editar una ruta, conserva sus propiedades y mantén los puntos fuera de los obstáculos del mapa. Las rutas de ejemplo usan un radio de detección de 140 px y uno de pérdida de 220 px para que los enemigos retomen su patrulla cuando el jugador se aleja.

## Estado actual y siguientes pasos
- Integrado: mapa TMX y capas visibles, movimiento con colisiones del mapa, salud y daño por contacto, animaciones Idle/Run/Attack1, tres tipos de rutas de patrulla configuradas en Tiled, enemigos con máquina de estados, cámara básica y guardado JSON de posición.
- Pendiente: inventario y misiones.
- El mapa tiene el mismo tamaño que la ventana actual (960 x 640), así que por ahora la cámara no necesita desplazarse. Si el mapa crece, la cámara permitirá recorrerlo.
- Las hojas de animación de este guerrero no incluyen una animación independiente para cada dirección; la orientación vertical sigue siendo provisional.
