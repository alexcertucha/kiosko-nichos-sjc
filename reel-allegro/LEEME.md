# Reel publicitario: Allegro Fiestas Infantiles (versión 1)

Formato: 1080×1920 (9:16), 30 fps, 24 s, H.264 + AAC. Listo para Reels, TikTok y Stories.

| Archivo | Para qué |
|---|---|
| `allegro_reel_con_musica.mp4` | Publicar tal cual o usar en anuncios pagados. La música es original y libre de derechos. |
| `allegro_reel_sin_musica.mp4` | Solo efectos de sonido, más bajitos, para ponerle un audio en tendencia desde Instagram. |
| `portada_gancho.jpg` / `portada_logo.jpg` | Portada del reel: elige una al publicar. |

## Guion (con tiempos)

| Tiempo | Escena | Qué busca |
|---|---|---|
| 0–2 s | "MAMÁ, PAPÁ: ¿OTRA FIESTA EN CASA? 😩", con tiradero cayendo y una X roja encima | Gancho: habla directo al cliente y muestra el problema |
| 2–4 s | Explosión de confeti: "¡Mejor celébralo en **Allegro**!" | Cambio brusco de color y ritmo: la solución |
| 4–5.5 s | "3 RAZONES para celebrar con nosotros 👇" | Deja una pregunta abierta: la gente se queda a ver las 3 |
| 5.5–11.5 s | 1) Un espacio hecho PARA NIÑOS · 2) Tú no limpias ¡NADA! · 3) Tú solo llegas y DISFRUTAS | Beneficios con contador de avance |
| 11.5–15.5 s | Agenda: los fines de semana se van tachando. "¡Aparta tu fecha HOY!" | Urgencia |
| 15.5–18.5 s | Simulación de chat: "Hola, quiero apartar fecha…" y la respuesta | Muestra lo fácil que es contactar |
| 18.5–24 s | Logo + "Aparta tu fecha por WhatsApp" + número + @usuario + "¡Te esperamos!" | Llamado a la acción. El final empata con el inicio para que el reel se repita en bucle |

## Pendiente para la versión 2

1. **Número de WhatsApp.** Ahora dice "Tu número aquí".
2. **Tus videos y fotos del local**, de preferencia los originales del celular, grabados en vertical. Los meto detrás de las 3 razones y en un recorrido rápido del salón.
3. **Tu logo** en PNG. Ahora el reel usa un logotipo hecho con letras.
4. Revisa que los textos de las razones describan bien tu local.

Para pasarme el material, súbelo a esta carpeta en GitHub (Add file → Upload files).

## Texto sugerido para la publicación

> ¿Otra fiesta en casa? 😩 ¡Mejor celébrala en Allegro! 🎉
> Tu peque se divierte, tú disfrutas y nosotros nos encargamos del resto. 🎈
> 📅 Los fines de semana se llenan rápido: escríbenos por WhatsApp y aparta tu fecha.
>
> #fiestasinfantiles #salondefiestas #fiestainfantil #cumpleañosinfantil #cumpleaños #fiestaskids #ideasparafiestas #salondefiestasinfantiles

Agrega también el hashtag de tu ciudad, por ejemplo #fiestasinfantiles[tuciudad].

## Consejos al publicar

- Haz que la portada se vea bien en tu perfil: Instagram la recorta al centro, en formato 4:5.
- Instagram no deja usar audios en tendencia en anuncios pagados. Para promocionar el reel usa la versión **con música**.
- Pon tu número y la palabra "WhatsApp" en las primeras líneas del texto.
- Responde rápido los mensajes que lleguen en las primeras horas.

## Volver a generar el video (carpeta `fuente/`)

Necesita Python 3 con Pillow, NumPy y SciPy, ffmpeg y las fuentes Lilita One y Poppins (Google Fonts). Indica dónde están con `REEL_FONTS=/ruta/`.
Los datos de la marca (nombre, @usuario, WhatsApp) están en `BRAND`, al principio de `render.py`.

```
python3 render.py cues cues.json && python3 music.py cues.json   # música y efectos
python3 render.py video video_raw.mp4                            # imagen
python3 mix.py                                                   # mezcla a -14 LUFS
```
