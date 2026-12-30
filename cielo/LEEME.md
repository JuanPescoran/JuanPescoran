# Cómo se dibuja este cielo

`cielo.py` pide mis datos públicos a GitHub y hace cuatro imágenes: español e inglés, para computadora y para celular. Corre solo cada día con `.github/workflows/cielo.yml`, sin claves mías ni servicios de otros.

| En el cielo | En GitHub |
|---|---|
| Una órbita | Un año |
| Una estrella en la órbita | Un día con contribuciones; brilla según cuántas |
| Un planeta | Un lenguaje; crece con los commits en repositorios donde es el principal |
| Una constelación | Una cuenta u organización, con los repositorios donde subí cambios |

Las estrellitas del fondo son adorno. Para dibujar sin internet: `python cielo/cielo.py --datos datos.json`.

La Tierra usa imágenes de la NASA y nubes de Tom Patterson (shadedrelief.com). Las letras son Bricolage Grotesque y Outfit, con licencia abierta: `LICENCIA-letras.txt`.
