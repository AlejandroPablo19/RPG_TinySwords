# RPG 2D - Tiny Swords + Tiled

Juego de acción hecho con Python, Pygame y mapas TMX cargados con Pytmx. La campaña contiene cinco niveles:

1. `camp.tmx`
2. `black_town.tmx`
3. `river_crossing.tmx` — río con espuma animada y puente.
4. `gold_mines.tmx` — vetas de oro y piedras recolectables.
5. `shepherds_field.tmx` — campo final con tropas rojas y negras de cinco clases, además de ovejas.

La campaña avanza al derrotar a todos los enemigos hostiles, cumplir los mecanismos del mapa y entrar en el area verde `SALIDA`; las ovejas son opcionales. El contador visible de enemigos y el temporizador se reinician en cada nivel; el tablero conserva tambien el total derrotado durante la campaña. Repetir la mision desde el tablero reinicia la campaña.

## Requisitos e instalación

- Python 3.13 recomendado.
- VS Code con la extensión Python.
- Tiled (solo para editar los mapas).

En PowerShell, desde la carpeta del proyecto:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python src/main.py
```

## Controles

- WASD o flechas: movimiento.
- Espacio: ataque cuerpo a cuerpo; K: segundo ataque.
- F: disparar una flecha en la dirección en que mira el jugador.
- X: saltar.
- J: defenderse; H: curarse usando agua.
- E: interactuar con mecanismos y puertas.
- I: abrir/cerrar el inventario.
- Dentro del inventario: flechas para seleccionar, E para usar, Q para descartar.
- P o Esc: pausar/reanudar.
- En pausa: el menu permite continuar, reiniciar, abrir configuracion o salir. R reinicia y Q sale.
- F5: guardar la posición en `saves/save.json`.
- En derrota o victoria: R reinicia; Esc sale.

En configuración se modifican volumen, resolución (960x640, 1280x720 o 1600x900), dificultad y asignación de movimiento, ataque, disparo, interacción, inventario y salto. Usa las flechas para elegir y cambiar valores; Enter inicia la reasignación de una tecla y Esc vuelve al menú de pausa.

## Sistemas del juego

- Cinco mapas con cámara de seguimiento y transiciones de campaña.
- Cada mapa tiene una zona `SALIDA` visible; solo se activa al derrotar a todos los enemigos hostiles y completar los mecanismos requeridos. Las ovejas no bloquean la salida.
- Animaciones del jugador para quieto, movimiento, salto, ataque, disparo, daño, curación, defensa y muerte.
- Cinco clases hostiles (`warrior`, `archer`, `lancer`, `monk`, `pawn`) y ovejas (`sheep`), con animaciones propias y efecto de muerte.
- Tres comportamientos de patrulla: recorrido A↔B, waypoints y máquina de estados.
- Colisiones con el escenario, daño de contacto y combate cuerpo a cuerpo o a distancia.
- Estadísticas globales: vidas, muertes, enemigos derrotados por nivel y campaña, puntaje, oro, flechas, tiempo y nivel actual. El tablero las muestra al pausar, ganar o perder.
- HUD durante la partida: estado del jugador arriba a la izquierda y objetivos del mapa arriba a la derecha.
- Música distinta por nivel, efectos de juego y volumen ajustable desde configuración.
- Recolección de botiquines, munición, llaves, potenciadores y carne. Cada potenciador recogido añade 20 segundos al tiempo y también queda disponible en el inventario para activar el aumento de daño. Los botiquines restauran vida y agua; comer carne recupera vida. Los enemigos dejan piedras de oro que se acumulan en el contador.
- Interruptores, puertas con llave y secuencia de palancas. En Black Town, la secuencia es 1-3-2 y la puerta requiere una llave.

## Edición de mapas en Tiled

Los mapas están en `assets/maps/`; los archivos `.tsx` están en `assets/tilesets/`. Los niveles del río, la mina y el campo utilizan tilesets y recursos incluidos en `assets/`. Mantén las rutas relativas al editar. Algunos mapas originales todavía apuntan al paquete Tiny Swords externo en `TNS/assets/tilesets`; esa carpeta debe estar disponible para abrir esos mapas en otra instalación.

### Rutas de patrulla y enemigos

La capa de objetos `Rutas_Patrulla` contiene objetos Polyline. Cada ruta admite estas propiedades:

- `patrol_type`: `segment`, `waypoints` o `state_machine`.
- `unit_type`: `red`, `black` o `neutral` (solo para ovejas).
- `enemy_type`: `warrior`, `archer`, `lancer`, `monk`, `pawn` o `sheep`.
- `speed`, `chase_speed`, `detection_radius` y `lose_radius`: valores positivos; el radio de pérdida debe superar al de detección y la velocidad de persecución a la de patrulla.
- `segment`: exactamente dos puntos alineados horizontal o verticalmente y `axis` configurado como `horizontal` o `vertical`.
- `waypoints` y `state_machine`: tres o más puntos.

### Objetos y mecanismos

- Capa `Objetos`: cada objeto requiere `item_type` (`medkit`, `ammo`, `key`, `powerup`, `meat` o `gold`); `amount` indica la cantidad. La carne entra al inventario; el oro se suma al contador.
- Capa `Salidas`: define las zonas rectangulares que permiten avanzar; la campaña requiere al menos una salida en cada mapa.
- Capa `Mecanismos`: `mechanism` debe ser `switch` o `door`. Los interruptores usan `puzzle_index`; las puertas pueden definir `requires_key`.
- Propiedad del mapa `puzzle_sequence`: orden requerido de los interruptores, separados por comas.

Mantén las rutas de patrulla y objetos fuera de obstáculos. Las colisiones del escenario y las capas visibles se cargan desde el TMX.
