# Análisis semanal de bolsa

Cada viernes a las 22:30 (hora de Madrid), GitHub ejecuta `screener.py` sobre unas 1.235 empresas.
Los resultados se guardan **cifrados** en la rama `datos` (`datos.tar.gz.enc`).
Claude los descarga, los descifra y prepara el informe interactivo.

- Cartera: secreto `CARTERA` (no aparece en el código público).
- Clave de cifrado: secreto `CLAVE`.
- Para lanzarlo a mano: pestaña **Actions** → "Analisis semanal de bolsa" → **Run workflow**.
