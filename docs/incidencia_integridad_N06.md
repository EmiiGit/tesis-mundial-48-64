# Incidencia de integridad N06

La ejecución GitHub Actions 40996727085 pasó 39 pruebas y falló en una: el SHA256 del archivo equipos_master_tesis.csv no coincidía con el manifiesto de N06.

La copia local auditada contenía 3308 bytes y dos saltos de línea finales; el blob de GitHub contiene 3307 bytes y un único salto final. Se comprobó que eliminar exclusivamente esa línea vacía produce exactamente el SHA256 observado en GitHub: a9f50a44168140275f16cdf468e7f6ada4f9ab6432f5eb0452d2ef33b1f962e6. También se verificó igualdad exacta de las tablas leídas con pandas.

Se alineó la copia local con el archivo ya versionado y se actualizó el manifiesto. No se modificaron ratings, equipos, simulaciones, resultados ni tolerancias de las pruebas. Se conserva la comprobación estricta de integridad; ahora su mensaje identifica el archivo que difiere. Se vuelve a ejecutar la validación completa en GitHub Actions.
