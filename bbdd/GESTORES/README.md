# ♻️ GESTORES DE RESIDUOS

Código: `GESTORES`. **No es un rubro generador**: son las empresas que **reciben, transportan,
valorizan o disponen** los residuos de los demás rubros. Aportan el **lado del destino** (REC / VAL / DF).

> Decisión: se incorpora a la estructura como un rubro/categoría más (tiene su propia encuesta).
> Conceptualmente alimenta los **destinos y la capacidad de valorización**, no la generación primaria.

## Bases típicas
- Encuesta a gestores (Google Form), SINADER/SIDREP (residuos recibidos), autorizaciones sanitarias.

## Variables sugeridas
`comuna`, `tipo_gestor` (reciclaje/valorización/transporte/disposición), `residuos_recibidos_ton`,
`capacidad_instalada_ton`, `tipos_residuo_aceptados`.

**Uso en el modelo:** valida los **destinos** declarados por los generadores y mide la **capacidad
regional de valorización** (insumo para análisis de brechas e infraestructura).
