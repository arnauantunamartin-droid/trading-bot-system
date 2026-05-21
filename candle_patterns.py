
def detectar_patrones(df):
    """
    Detecta patrones de velas japonesas en las ultimas 2 velas.
    Retorna (score, descripcion)
    """
    try:
        if df is None or len(df) < 2:
            return 0, ""

        # Vela actual y anterior
        o1 = float(df["Open"].iloc[-2])
        h1 = float(df["High"].iloc[-2])
        l1 = float(df["Low"].iloc[-2])
        c1 = float(df["Close"].iloc[-2])

        o2 = float(df["Open"].iloc[-1])
        h2 = float(df["High"].iloc[-1])
        l2 = float(df["Low"].iloc[-1])
        c2 = float(df["Close"].iloc[-1])

        body1 = abs(c1 - o1)
        body2 = abs(c2 - o2)
        range1 = h1 - l1
        range2 = h2 - l2

        patterns = []
        score = 0

        # DOJI — cuerpo muy pequeño
        if range2 > 0 and body2 / range2 < 0.1:
            patterns.append("Doji (indecision)")
            score += 0

        # MARTILLO — sombra inferior larga, cuerpo pequeno arriba
        lower_shadow2 = min(o2, c2) - l2
        upper_shadow2 = h2 - max(o2, c2)
        if range2 > 0 and lower_shadow2 > body2 * 2 and upper_shadow2 < body2 * 0.5:
            patterns.append("Martillo (BUY)")
            score += 18

        # ESTRELLA FUGAZ — sombra superior larga, cuerpo pequeno abajo
        if range2 > 0 and upper_shadow2 > body2 * 2 and lower_shadow2 < body2 * 0.5:
            patterns.append("Estrella fugaz (SELL)")
            score -= 18

        # MARUBOZU ALCISTA — vela verde sin sombras
        if c2 > o2 and range2 > 0 and body2 / range2 > 0.9:
            patterns.append("Marubozu alcista (BUY fuerte)")
            score += 15

        # MARUBOZU BAJISTA — vela roja sin sombras
        if c2 < o2 and range2 > 0 and body2 / range2 > 0.9:
            patterns.append("Marubozu bajista (SELL fuerte)")
            score -= 15

        # ENGULFING ALCISTA — vela verde engulle vela roja anterior
        if c1 < o1 and c2 > o2 and c2 > o1 and o2 < c1:
            patterns.append("Engulfing alcista (BUY muy fuerte)")
            score += 22

        # ENGULFING BAJISTA — vela roja engulle vela verde anterior
        if c1 > o1 and c2 < o2 and c2 < o1 and o2 > c1:
            patterns.append("Engulfing bajista (SELL muy fuerte)")
            score -= 22

        # HARAMI ALCISTA — vela pequena dentro de vela grande bajista
        if c1 < o1 and body2 < body1 * 0.5 and c2 > c1 and o2 < o1:
            patterns.append("Harami alcista")
            score += 12

        # HARAMI BAJISTA — vela pequena dentro de vela grande alcista
        if c1 > o1 and body2 < body1 * 0.5 and c2 < c1 and o2 > o1:
            patterns.append("Harami bajista")
            score -= 12

        desc = " | ".join(patterns) if patterns else ""
        return score, desc

    except Exception as e:
        return 0, ""
