def generate_insights(df, top_metrics, group_cols, main_group, date_cols, missing, dupes):
    findings = []

    # Ana metrik her zaman ilk sırada
    main_metric = top_metrics[0] if top_metrics else None

    # Trend — ana metrik için
    if date_cols and main_metric:
        try:
            s = df[main_metric].dropna()
            if len(s) >= 4:
                h1 = float(s.iloc[:len(s) // 2].mean())
                h2 = float(s.iloc[len(s) // 2:].mean())
                if h1 != 0:
                    chg = (h2 - h1) / abs(h1) * 100
                    if chg > 10:
                        findings.append({'text': f'{main_metric}: zaman içinde %{abs(chg):.1f} artış gözlemlendi.',
                                         'tag': 'important', 'icon': '📈'})
                    elif chg < -10:
                        findings.append({'text': f'{main_metric}: zaman içinde %{abs(chg):.1f} düşüş gözlemlendi.',
                                         'tag': 'critical', 'icon': '📉'})
                    else:
                        findings.append(
                            {'text': f'{main_metric}: zaman içinde stabil seyretti.', 'tag': 'info', 'icon': '📊'})
        except Exception:
            pass

    # Grup karşılaştırması — tüm top_metrics için
    if main_group and top_metrics:
        for m in top_metrics:
            try:
                g = df.groupby(main_group)[m].mean().sort_values(ascending=False)
                if len(g) >= 2:
                    tv, bv = float(g.iloc[0]), float(g.iloc[-1])
                    tl, bl = str(g.index[0]), str(g.index[-1])
                    diff = ((tv - bv) / abs(bv) * 100) if bv != 0 else 0
                    findings.append({
                                        'text': f'{main_group} bazında en yüksek {m}: {tl} ({tv:,.1f}). En düşük: {bl} ({bv:,.1f}). Aradaki fark: %{diff:.0f}.',
                                        'tag': 'critical', 'icon': '🏆'})
            except Exception:
                pass

    # Korelasyon — tüm metrik çiftleri
    if len(top_metrics) >= 2:
        for i in range(len(top_metrics)):
            for j in range(i + 1, len(top_metrics)):
                try:
                    r = float(df[top_metrics[i]].corr(df[top_metrics[j]]))
                    if r > 0.75:
                        findings.append({
                                            'text': f'{top_metrics[i]} ve {top_metrics[j]} arasında güçlü pozitif ilişki var (r={r:.2f}).',
                                            'tag': 'important', 'icon': '🔗'})
                    elif r < -0.75:
                        findings.append({'text': f'{top_metrics[i]} ve {top_metrics[j]} ters orantılı (r={r:.2f}).',
                                         'tag': 'important', 'icon': '🔀'})
                except Exception:
                    pass

    # Aykırı değer — tüm metrikler
    for m in top_metrics:
        try:
            q1 = float(df[m].quantile(0.25))
            q3 = float(df[m].quantile(0.75))
            iqr = q3 - q1
            outs = df[(df[m] < q1 - 1.5 * iqr) | (df[m] > q3 + 1.5 * iqr)]
            if len(outs) > 0:
                findings.append({
                                    'text': f'{m} sütununda {len(outs)} aykırı değer tespit edildi (%{len(outs) / max(len(df), 1) * 100:.1f}).',
                                    'tag': 'info', 'icon': '🔍'})
        except Exception:
            pass

    # Varyasyon — ana metrik
    if main_metric:
        try:
            mean_val = float(df[main_metric].mean())
            if mean_val != 0:
                cv = float(df[main_metric].std()) / abs(mean_val)
                if cv > 0.5:
                    findings.append({
                                        'text': f'{main_metric} değerlerinde yüksek varyasyon mevcut (CV={cv:.2f}). Homojen bir dağılım yok.',
                                        'tag': 'info', 'icon': '⚡'})
        except Exception:
            pass

    # Ortalama / Min / Max — ana metrik
    if main_metric:
        try:
            mean_val = round(float(df[main_metric].mean()), 2)
            max_val = round(float(df[main_metric].max()), 2)
            min_val = round(float(df[main_metric].min()), 2)
            findings.append(
                {'text': f'{main_metric} — Ortalama: {mean_val}, En yüksek: {max_val}, En düşük: {min_val}.',
                 'tag': 'info', 'icon': '📊'})
        except Exception:
            pass

    # Kalite
    if missing > 0:
        findings.append(
            {'text': f'{missing} eksik değer tespit edildi. Analiz kalitesini etkileyebilir.', 'tag': 'critical',
             'icon': '⚠️'})
    if dupes > 0:
        findings.append(
            {'text': f'{dupes} tekrarlı satır bulundu. Temizlenmesi önerilir.', 'tag': 'important', 'icon': '🔁'})

    # Tekrar eden bulguları temizle
    seen = set()
    unique_findings = []
    for f in findings:
        if f['text'] not in seen:
            seen.add(f['text'])
            unique_findings.append(f)

    order = {'critical': 3, 'important': 2, 'info': 1}
    unique_findings.sort(key=lambda x: order.get(x.get('tag', 'info'), 1), reverse=True)
    return unique_findings[:6]