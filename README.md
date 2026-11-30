# Tesis — Mundial 48 vs. 64 equipos

Comparación cuantitativa de los incentivos competitivos y la paridad de los
partidos entre el formato de 48 equipos de la Copa Mundial de la FIFA 2026 y
un formato alternativo, simétrico, de 64 equipos.

La tesis utiliza simulaciones de Monte Carlo para estudiar:

- partidos *stakeless* respecto de la **clasificación** (partidos donde al menos un equipo llega a J3 ya clasificado o ya eliminado bajo la definición operativa de la tesis);
- oportunidades de colusión;
- dependencia de resultados entre grupos;
- paridad competitiva de los partidos;
- sensibilidad de los resultados según las 16 selecciones adicionales en el formato de 64 equipos;
- sensibilidad estructural al sorteo de grupos, con múltiples sorteos válidos en 48 y 64.

## Diseño comparativo actual

La tesis separa explícitamente tres referencias que no deben confundirse:

- **48-real-observado:** reconstrucción descriptiva del Mundial 2026 con los grupos, la cronología y los 72 resultados efectivamente observados. Es una única realización y no tiene inferencia Monte Carlo.
- **48-grupos-reales-MC:** se mantienen los grupos reales de 2026, pero se simulan repetidamente los resultados de los partidos. Sirve como referencia condicionada a ese sorteo concreto.
- **48-redraw:** comparación estructural principal. Los mismos 48 participantes se redistribuyen mediante múltiples redraws válidos y, dentro de cada sorteo, se simulan múltiples torneos.

El formato de 64 se compara estructuralmente con **48-redraw**, no con una única realización observada. Se consideran dos composiciones: 64-confederaciones y 64-Elo.

Los redraws de 48 conservan los bombos reales, México A1, Canadá B1 y USA D1, restricciones confederativas y de play-offs, la separación de los cuatro primeros sembrados en pathways opuestos y el patrón oficial de posiciones del sorteo 2026. Para la comparación estructural se fijó como objetivo dar el mismo peso a las asignaciones válidas. Un rechazo completo al estilo de Csató–Gyimesi resultó demasiado costoso con todas las restricciones 2026, por lo que la implementación final usa una cadena MCMC con propuestas simétricas y distribución uniforme estacionaria. Cada sorteo guardado se obtiene tras 5000 pasos y la mezcla se valida empíricamente en Notebook 03. El mismo principio se usa en el contrafactual de 64.

Para inferencia Monte Carlo en los análisis estructurales, el **sorteo** se trata como unidad independiente: primero se promedian los torneos dentro de cada sorteo y luego se calculan errores estándar e intervalos entre sorteos.

## Pregunta de investigación

> ¿Cómo cambian los incentivos de los equipos y la paridad de los partidos al
> pasar del formato de 48 equipos a uno simétrico de 64?

## Bibliografía y enlaces importantes

### Papers centrales

1. **Csató y Gyimesi (2026)**  
   *Increasing competitiveness by imbalanced groups: The example of the 48-team FIFA World Cup.*  
   *European Journal of Operational Research.*

   - [Artículo en ScienceDirect](https://www.sciencedirect.com/science/article/pii/S037722172500935X)
   - **Por qué es central:** estudia específicamente el formato de 48 equipos,
     con 12 grupos de cuatro y clasificación de los ocho mejores terceros.
   - **Cómo se usa en esta tesis:** sirve para definir y medir partidos
     *stakeless*, distinguir entre equipos ya clasificados y ya eliminados,
     implementar una versión ponderada por la *win expectancy* del equipo sin
     incentivos y orientar el diseño de las simulaciones de Monte Carlo.
   - **Precisión importante:** la literatura respalda la construcción de la
     métrica, pero nuestros valores numéricos no se interpretan como una
     replicación de los de Csató y Gyimesi, porque cambian participantes,
     calendario, información disponible y formato comparado.
   - **Relación con el proyecto:** es la referencia más directa para el
     escenario base de 48 equipos.

2. **Guajardo y Krumer (2024)**  
   *Tournament design for a FIFA World Cup with 12 four-team groups: Every win matters.*  
   En *The Palgrave Handbook on the Economics of Manipulation in Sport.*

   - [Capítulo en Springer](https://link.springer.com/chapter/10.1007/978-3-031-63581-6_11)
   - **Por qué es central:** analiza los incentivos y problemas de diseño del
     Mundial con 12 grupos de cuatro equipos.
   - **Cómo se usa en esta tesis:** aporta el marco conceptual para estudiar
     la comparación entre terceros de distintos grupos, la asimetría de
     información, los incentivos a ciertos resultados y los partidos sin
     relevancia competitiva.
   - **Relación con el proyecto:** fundamenta por qué un formato de 64 equipos,
     con 16 grupos de cuatro y clasificación exclusiva de los dos primeros,
     podría reducir la dependencia entre grupos.

3. **Álvarez et al. (2025)**  
   *Data science approach to simulating the FIFA World Cup Qatar 2022 at a website in tribute to Maradona.*  
   *Computational Statistics*, 40(4), 2223–2247. DOI: 10.1007/s00180-024-01557-3.

   - **Por qué es relevante:** documenta el proyecto 301060 y una metodología
     reproducible para obtener probabilidades de eventos de un Mundial mediante
     un modelo probabilístico de fútbol y simulación.
   - **Cómo se usa en esta tesis:** como antecedente de arquitectura de
     simulación y comunicación de probabilidades de torneo.
   - **Importante:** el modelo de Álvarez et al. es un modelo Poisson competitivo
     con fortalezas de ataque/defensa inspirado en Dixon–Coles. **No es la fuente
     del modelo Elo → goles usado en esta tesis.** Esa parametrización proviene
     de Csató y Gyimesi / Football Rankings.

### Antecedentes sobre incentivos y diseño de torneos

4. **Truta (2018)**  
   *FIFA Does it Right: 2026 FIFA World Cup Does not Increase the Number of Non-Competitive Matches.*

   - [Preprint en arXiv](https://arxiv.org/pdf/1808.05858)
   - **Por qué es relevante:** analiza partidos no competitivos y posibles
     escenarios de colusión en el formato de grupos de tres equipos inicialmente
     propuesto para el Mundial 2026.
   - **Cómo se usa en esta tesis:** funciona como antecedente histórico y
     conceptual sobre cómo el formato y el orden de los partidos pueden alterar
     los incentivos.
   - **Limitación:** no estudia el formato final de 12 grupos de cuatro, por lo
     que no será la referencia metodológica principal.

5. **Csató (2020)**  
   *The incentive (in)compatibility of group-based qualification systems.*

   - **Por qué es relevante:** formaliza cuándo un sistema de clasificación por
     grupos puede generar incentivos incompatibles.
   - **Cómo se usa en esta tesis:** aporta definiciones y marco teórico para
     evaluar incentivos, manipulación y reglas de clasificación.

6. **Csató (2022)**  
   *Quantifying incentive (in)compatibility: A case study from sports.*

   - **Por qué es relevante:** propone cuantificar mediante simulaciones la
     frecuencia de escenarios donde una manipulación puede ser conveniente.
   - **Cómo se usa en esta tesis:** orienta el análisis de oportunidades
     de colusión y posibles extensiones sobre *tanking*.

7. **Chater et al. (2021)**  
   *Fixing match-fixing: Optimal schedules to promote competitiveness.*

   - **Por qué es relevante:** estudia cómo el calendario y el orden de los
     partidos pueden afectar la competitividad e incentivar comportamientos
     estratégicos.
   - **Cómo se usa en esta tesis:** sirve para fundamentar el análisis del orden
     temporal de la última fecha y la ventaja informativa entre grupos.

### Construcción del formato de 64 equipos

8. **Krumer y Moreno-Ternero (2023)**  
   *The Allocation of Additional Slots for the FIFA World Cup.*

   - **Por qué es relevante:** analiza la distribución de cupos adicionales
     para una Copa Mundial ampliada.
   - **Cómo se usa en esta tesis:** ayuda a justificar alternativas reproducibles
     para elegir las 16 selecciones adicionales del escenario de 64 equipos.

9. **FIFA (2026)**  
   *Regulations for the FIFA World Cup 2026.*

   - **Por qué es central:** contiene las reglas oficiales de la fase de grupos,
     clasificación de mejores terceros y criterios de desempate.
   - **Cómo se usa en esta tesis:** es la fuente normativa para implementar
     correctamente el formato de 48 equipos.

## Perfiles de autores para ampliar la búsqueda

- [Perfil de Google Scholar del autor/a](https://scholar.google.cl/citations?view_op=list_works&hl=no&user=xje88NkAAAAJ&sortby=pubdate)

Este perfil no se cita como fuente académica. Se utiliza para encontrar trabajos
recientes sobre diseño de torneos, compatibilidad de incentivos, clasificación
por grupos, manipulación y simulación de competencias deportivas.

## Estructura actual del repositorio

```text
tesis-mundial-48-64/
├── Datos/
│   └── processed/                  # participantes, Elo, grupos, fixture y artefactos congelados
├── notebooks/
│   ├── 01_modelo_probabilistico_partido.ipynb
│   ├── 02_simulacion_fase_grupos.ipynb
│   ├── 03_simulacion_torneo_completo.ipynb
│   ├── 04_estados_competitivos_stakeless.ipynb
│   ├── 05_dependencia_intergrupal_colusion.ipynb
│   └── 06_paridad_competitiva.ipynb
├── src/
│   ├── modelo_partido.py
│   ├── simulacion_grupos.py
│   ├── simulacion_torneo.py
│   ├── metricas_incentivos.py
│   ├── metricas_intergrupal_colusion.py
│   └── metricas_paridad.py
├── scripts/
│   └── run_final_experiments.py    # convergencia + corridas definitivas N04–N06
├── Resultados/
│   └── finales/                    # corridas, resúmenes, IC95, convergencia y figuras
└── docs/github-actions/
    └── final_analysis.yml           # ejecución manual reproducible
```

## Ejecución y resultados vigentes

El único modelo usa +100 Elo para Canadá, México y Estados Unidos frente a no anfitriones, con calibraciones home/away. Entre dos anfitriones no se bonifica a ninguno. El parámetro rechaza otros valores.

```bash
python -m pip install -r requirements.txt
python -m pytest -q tests
python -m scripts.validate_draws
python -m scripts.run_refined_analysis
python -m scripts.execute_notebooks
```

En entornos que no permiten sockets, `python -m scripts.execute_notebooks --in-process` ejecuta las mismas celdas mediante IPython, en un proceso limpio por notebook, y guarda sus salidas reales.

- N04/N05: 2.000 torneos con grupos reales; 300 sorteos ×60 torneos en cada escenario estructural.
- N06: los mismos 300 sorteos de cada escenario; una observación por sorteo.
- MCMC: 5.000 propuestas por cadena con semilla propia; 300 particiones únicas y válidas por escenario, reproducidas desde las semillas.
- Comparación emparejada del detector sobre la muestra original; ampliación anidada 15/30/60 en los mismos sorteos.
- Resultados actuales: `Resultados/actuales/`; semillas y grupos: `Datos/diseno/`.
- [Informe de resultados, precisión y limitaciones](docs/validacion_actual.md).

El cálculo de incertidumbre usa medias por sorteo y t/Welch. Los seis objetivos de precisión de N04 se cumplen en la corrida actual. Esto no prueba convergencia exacta del MCMC ni valida predictivamente el modelo.

**Detector mejorado:** N04/N05 incorporan desempates certificables y cotas de terceros pendientes usando J1/J2 conocidas. Conservan una sobreaproximación prudente de resultados futuros. Véase [comparación y limitaciones](docs/mejora_detector_y_60.md) y [cambios para el resumen N04](docs/cambios_resumen_N04.md).

Los resultados **vigentes** están exclusivamente en `Resultados/actuales/`. La muestra histórica `Resultados/base_15_detector_puntos/` se conserva **únicamente como testigo de regresión**: `scripts/run_refined_analysis.py` la necesita para verificar el cambio de detector. No utilizar sus porcentajes como resultados actuales. Los informes `docs/validacion_base_15.md` y `Resultados/auditoria_*/` documentan etapas o comprobaciones técnicas; véanse [estado de validación](docs/validacion_actual.md) y [guía de archivos](Resultados/README.md).

El manuscrito completo se edita fuera de este repositorio (Overleaf) e incorpora los resultados de la muestra vigente, incluidos los Elo efectivos de N06. La carpeta `manuscrito/` contiene **fragmentos de integración**, no una copia íntegra o necesariamente sincronizada de la tesis. La revisión científica del manuscrito con los directores es una etapa separada de las pruebas de código.


### Auditoría específica N04–N05 (29/10/2026)

Se conserva el diseño 2.000 / 300×60 y los resultados canónicos. [Informe de precisión, testigos y prueba del cero robusto en 64](docs/auditoria_precision_N04_N05.md); [cambios para los resúmenes](docs/cambios_resumen_N05_auditoria.md). El 50,97% mide posible dependencia según el detector conservador: la auditoría de casos no certifica exactitud global. Reproducir con `python -m scripts.audit_n05_precision` y `python -m scripts.document_n05_audit`.

## Control de versiones y validación

La rama `main` presenta la versión pública vigente. La misma versión está disponible en `analysis/precision-300-draws`.

- [Plan de validación y estado verificable](docs/validacion_actual.md).
- [Qué archivos son canónicos, históricos o auditorías](Resultados/README.md).
- [Plantilla de validación N01–N06](docs/github-actions/final_analysis.yml). Comprobar estado y SHA del commit; una prueba local aprobada no equivale a una ejecución remota aprobada.

El último commit de N06 conserva como métricas principales `cba1_elo_efectivo` y `media_gap_elo_efectivo`; `media_gap_elo_base` permanece como indicador secundario. Esta actualización no cambió las simulaciones de N04/N05 ni requirió nuevos sorteos.

### Auditoría específica N06

Validación de 900 sorteos y 79.200 enfrentamientos, precisión por prefijos y explicación de las diferencias entre CB1A y gap Elo: [informe](docs/auditoria_N06.md), [resumen para lectura](docs/resumen_N06.md). Los resultados canónicos se conservan. Reproducir con `python -m scripts.audit_n06` y `python -m scripts.document_n06_audit`.

### Validación final de los resultados cerrados

Desde la raíz del repositorio, con Python 3.12 y las
dependencias fijadas en `requirements.txt`:

```bash
python -m pip install -r requirements.txt
python -m pytest -q tests
python -m scripts.execute_notebooks
python -m scripts.verify_current_results
```

La plantilla de GitHub Actions define esta validación sobre los resultados guardados: mantiene
los controles estrictos de hashes, diseño, semillas, métricas, intervalos y
testigos; no vuelve a generar los 900 sorteos ni los 56.000 torneos. La ejecución
anterior 41547499020 ya reprodujo ambos experimentos y sus corridas y resúmenes
N04–N06 coinciden byte por byte con los versionados.

Los notebooks se ejecutan en una copia temporal. Sus salidas reales se guardan
en `Resultados/ejecuciones_notebooks/`; los originales sellados y las figuras
canónicas se conservan. Cualquier error de celda o cambio en código, datos,
notebooks originales o tablas numéricas aborta la validación. No se actualiza
`actualizacion_n06.json` ni se recalculan sus hashes para aceptar diferencias.
`verify_current_results` comprueba primero la integridad y después escribe el
informe de esa ejecución y su inventario; estos son evidencia de validación,
no una nueva versión de los resultados científicos.

La reproducción completa sigue disponible mediante los scripts de la sección
anterior y las auditorías N05/N06; debe hacerse en otra copia del repositorio
para comparar sus salidas con los resultados cerrados. Las semillas y diseños
están en `Datos/diseno/`; los datos congelados, en `Datos/processed/`.

**Trazabilidad:** `4c831726e84ca4d677d0f1e47102153cce534f39` identifica la
versión numérica definitiva. El SHA que muestre la ejecución final aprobada
identifica además la corrección técnica. `source_sha256_simulacion` en
`manifest.json` conserva la procedencia de N04/N05; `source_sha256` identifica
las fuentes posteriores a la actualización N06. El informe histórico
`verificacion_final.json` no sustituye esa distinción.


### Trazabilidad de la publicación

- Resultados de referencia. El commit privado `4c831726e84ca4d677d0f1e47102153cce534f39` corresponde a la [primera instantánea pública](https://github.com/EmiiGit/tesis-mundial-48-64/commit/17308b44539d8d58fc15f15cd77f57cd7e4eba14).
- Validación automatizada. La ejecución 45629490997 finalizó correctamente sobre el commit privado `2a76508d5e9f33a5aa01f0b5bdf7265514affde5` el 25 de noviembre de 2026. La versión pública vigente conserva su código científico, sus datos, sus semillas y sus resultados guardados.
- Los hashes de origen y el registro de ejecución pertenecen al archivo privado. La definición del workflow está guardada como [plantilla](docs/github-actions/final_analysis.yml).
- El registro `Resultados/actuales/sha256.json` conserva los hashes históricos. La publicación sustituyó rutas de usuario por rutas relativas en salidas de texto de N01, N02 y N03. Las celdas de código y el resto de las salidas se conservaron.

| Notebook | SHA-256 público |
|---|---|
| `notebooks/01_modelo_probabilistico_partido.ipynb` | `ebf076bdbdf8c1d23494bb631feefe1db87c2b48fe55c82424eb76bbc177bd49` |
| `notebooks/02_simulacion_fase_grupos.ipynb` | `602f015d8558017d33233a096c06b606ce628b0d1cd1213e6e886f3787efdf27` |
| `notebooks/03_simulacion_torneo_completo.ipynb` | `56449134bbe10ce3614eb282d6dda4ee3105f311b1426c6e3c05022b98875c74` |
