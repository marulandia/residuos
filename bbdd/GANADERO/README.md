# 🐄 GANADERO (RSI)

Código de rubro: `GANA`. Tipo de residuo: **RSI** (orgánico animal).

## Bases típicas
- **Censo agropecuario INE** (multi-rubro: agrícola + ganadero), masa ganadera ODEPA/SAG.

## Variables productivas (VP) y columnas sugeridas
`comuna`, `cabezas_bovino`, `cabezas_ovino`; residuos: `estiercol_bovino_ton`, `estiercol_ovino_ton`.

## Cifras del informe — ¡OJO con teórica vs manejable!
- Total ganadero **TEÓRICO: 946.422 ton/año** — el mayor flujo del modelo, pero **no recolectable** en su mayoría.
- Bovino: 789.647 ton/año (83,5%); ovino: 130.020 ton/año (13,8%).
- **Fracción manejable: solo 5–15% → ~80.000–160.000 ton/año.** La plataforma guarda **ambos** valores (`ajuste = TEORICA | MANEJABLE`).
- **Calendario:** generación fisiológica continua.
- **Índice:** PIB + IAS-RSI.
