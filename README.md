# Agente de inversiones

Analiza mercados globales y argentinos, la cartera de Cocos Capital y busca oportunidades.
Corre como tareas programadas de Claude y envía los informes por Gmail.

- `cartera.json` — posiciones actuales, modelo objetivo y reglas.
- `run.py --modo apertura|cierre|semanal|mensual` — junta datos y genera `salida/contexto_<modo>.json`.
- `INSTRUCCIONES.md` — cómo Claude analiza y escribe cada informe.
- `historial/` — valor diario de la cartera y registro de recomendaciones.

Fuentes gratuitas: DolarAPI, ArgentinaDatos, data912, Yahoo Finance, CoinGecko, Google News RSS.
Sin dependencias: solo Python 3 estándar.
