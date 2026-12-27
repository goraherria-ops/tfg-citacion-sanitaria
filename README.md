# Rediseño de un módulo de citación sanitaria para prevenir errores

Prototipo funcional desarrollado como Trabajo Fin de Estudios (TFE) del **Grado en Ingeniería Informática** de la **Universidad Internacional de La Rioja (UNIR)**[cite: 1].

- **Autora:** Nerea Alkorta Zabaleta[cite: 1]
- **Directora:** Maribel Mendonça Da Mata[cite: 1]
- **Contexto:** Propuesta de rediseño y evaluación de usabilidad centrada en las operaciones de crear, modificar y anular citas, tomando como referencia el módulo de citación de ATEA (Osakidetza) y trabajando exclusivamente con datos ficticios[cite: 1].

## Contenido del repositorio

- `app.py`: aplicación web en Flask[cite: 2, 5].
- `db.py`: creación de tablas y carga inicial de datos ficticios en SQLite[cite: 4, 5].
- `seed.py`: script de apoyo para datos de prueba.
- `citacion.db`: base de datos SQLite de ejemplo (datos ficticios)[cite: 3, 4, 5].
- `Medicos_Servicios.ods`: referencia de servicios y profesionales.
- `templates/` y `static/`: plantillas HTML y recursos estáticos de la interfaz[cite: 5].
- `validaciones.py` y `test_validaciones.py`: reglas de validación y comprobaciones con `pytest` (si los añades al repo).
- `LICENSE`: licencia abierta del proyecto.

## Puesta en marcha (entorno local)

1. Instala las dependencias necesarias (Python, Flask y, si usas las pruebas, `pytest`)[cite: 1, 2].
2. Inicializa o comprueba la base de datos ficticia con `python db.py`[cite: 4].
3. Ejecuta la aplicación con `python app.py` y abre la dirección local que muestre la terminal[cite: 2].

## Privacidad y alcance

Este prototipo no conecta con sistemas reales ni contiene datos clínicos o personales reales; toda la información empleada es ficticia y tiene fines estrictamente académicos[cite: 1, 2, 4].

## Licencia

Este proyecto se distribuye bajo licencia abierta (ver archivo `LICENSE`).
