import json
import math
import pandas as pd

def generate_main_chart(df, main_measure, main_group, date_cols):
    if not main_measure:
        return {'labels': '[]', 'values': '[]', 'type': 'bar', 'title': '—'}
    labels, values, chart_type, title = [], [], 'bar', 'Analiz'
    if date_cols and not main_group:
        chart_type = 'line'
        dc = date_cols[0]
        try:
            t = df[[dc, main_measure]].dropna().copy()
            try:
                t[dc] = pd.to_datetime(t[dc])
                t = t.sort_values(dc)
            except Exception:
                pass
            t[dc] = t[dc].astype(str)
            t = t.head(30)
            labels = t[dc].tolist()
            values = [round(float(v), 2) for v in t[main_measure]]
            title = f'{main_measure} — Zaman Serisi'
        except Exception:
            pass
    elif main_group:
        try:
            g = df.groupby(main_group)[main_measure].mean().sort_values(ascending=False).head(12)
            labels = [str(l) for l in g.index]
            values = [round(float(v), 2) for v in g.values]
            title = f'Ortalama {main_measure} — {main_group} Bazında'
        except Exception:
            pass
    else:
        try:
            labels = [str(i+1) for i in range(min(25, len(df)))]
            values = [round(float(v), 2) for v in df[main_measure].fillna(0).head(25)]
            title = f'{main_measure} Dağılımı'
        except Exception:
            pass
    return {'labels': json.dumps(labels), 'values': json.dumps(values), 'type': chart_type, 'title': title}


def generate_pie_chart(df, main_group, main_measure):
    if not main_group or not main_measure:
        return {'labels': '[]', 'values': '[]'}
    try:
        g = df.groupby(main_group)[main_measure].sum().sort_values(ascending=False).head(7)
        return {
            'labels': json.dumps([str(l) for l in g.index]),
            'values': json.dumps([round(float(v), 2) for v in g.values])
        }
    except Exception:
        return {'labels': '[]', 'values': '[]'}


def generate_second_chart(df, top_metrics, main_group):
    if len(top_metrics) < 2:
        return {'labels': '[]', 'values': '[]', 'values2': '[]', 'title': '—', 'm1': '', 'm2': '', 'chart2_type': 'bar'}
    try:
        m1, m2 = top_metrics[0], top_metrics[1]

        # Gruplama varsa — grup bazında bar karşılaştırma
        if main_group:
            g1 = df.groupby(main_group)[m1].mean().sort_values(ascending=False).head(8)
            g2 = df.groupby(main_group)[m2].mean().reindex(g1.index)
            return {
                'labels': json.dumps([str(l) for l in g1.index]),
                'values': json.dumps([round(float(v), 2) for v in g1.values]),
                'values2': json.dumps([round(float(v) if not math.isnan(float(v)) else 0, 2) for v in g2.values]),
                'title': f'{m1} vs {m2}',
                'm1': m1, 'm2': m2,
                'chart2_type': 'bar',
            }

        # Gruplama yoksa — zaman serisi line karşılaştırma
        else:
            labels = [str(i+1) for i in range(min(30, len(df)))]
            v1 = [round(float(v), 2) for v in df[m1].fillna(0).head(30)]
            v2 = [round(float(v), 2) for v in df[m2].fillna(0).head(30)]

            from dashboard.services.analyzer import detect_column_roles
            roles = detect_column_roles(df)
            if roles['date_columns']:
                dc = roles['date_columns'][0]
                try:
                    temp = df[[dc, m1, m2]].dropna().copy()
                    try:
                        temp[dc] = pd.to_datetime(temp[dc])
                        temp = temp.sort_values(dc)
                    except Exception:
                        pass
                    temp = temp.head(30)
                    labels = temp[dc].astype(str).tolist()
                    v1 = [round(float(v), 2) for v in temp[m1]]
                    v2 = [round(float(v), 2) for v in temp[m2]]
                except Exception:
                    pass

            return {
                'labels': json.dumps(labels),
                'values': json.dumps(v1),
                'values2': json.dumps(v2),
                'title': f'{m1} vs {m2} — Zaman Serisi',
                'm1': m1, 'm2': m2,
                'chart2_type': 'line',
            }

    except Exception:
        return {'labels': '[]', 'values': '[]', 'values2': '[]', 'title': '—', 'm1': '', 'm2': '', 'chart2_type': 'bar'}
