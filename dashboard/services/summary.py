def generate_summary(df, top_metrics, main_group, date_cols, stats):
    parts = []
    parts.append(f"Dataset {stats['rows']:,} satır ve {stats['columns']} sütundan oluşmaktadır.")
    if top_metrics:
        parts.append(f"Analiz edilen temel metrikler: {', '.join(top_metrics[:3])}.")
    if main_group and top_metrics:
        try:
            g = df.groupby(main_group)[top_metrics[0]].mean().sort_values(ascending=False)
            if len(g) >= 2:
                parts.append(f"{main_group} bazında en güçlü: {g.index[0]}. En düşük: {g.index[-1]}.")
        except Exception:
            pass
    if date_cols:
        parts.append("Zaman boyutu mevcut — trend analizi yapılabilir.")
    q = stats['quality_score']
    if q >= 90:
        parts.append("Veri kalitesi yüksek, sonuçlar güvenilirdir.")
    elif q >= 70:
        parts.append(f"Veri kalitesi orta düzeyde ({q}/100). {stats['missing_values']} eksik değer tespit edildi.")
    else:
        parts.append(f"Veri kalitesi düşük ({q}/100). Analiz öncesi temizleme önerilir.")
    return ' '.join(parts)
