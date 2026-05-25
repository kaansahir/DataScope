import pandas as pd

def load_dataframe(file_path):
    fp = str(file_path).lower()
    if fp.endswith('.csv') or fp.endswith('.txt'):
        for enc in ['utf-8', 'latin-1', 'cp1254']:
            try:
                return pd.read_csv(file_path, encoding=enc)
            except Exception:
                continue
    return pd.read_excel(file_path)

def get_basic_stats(df):
    total_missing = int(df.isnull().sum().sum())
    duplicate_rows = int(df.duplicated().sum())
    total_cells = df.shape[0] * df.shape[1]
    quality = 100
    if total_cells > 0:
        missing_pct = total_missing / total_cells
        quality -= int(missing_pct * 80)
    if duplicate_rows > 0:
        dup_pct = duplicate_rows / max(df.shape[0], 1)
        quality -= int(dup_pct * 40)
    return {
        'rows': df.shape[0],
        'columns': df.shape[1],
        'missing_values': total_missing,
        'duplicate_rows': duplicate_rows,
        'quality_score': max(0, quality),
    }

def detect_column_roles(df):
    numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
    date_cols, id_cols, measure_cols, group_cols = [], [], [], []
    for col in df.columns:
        cl = str(col).lower()
        if any(k in cl for k in ['id','_id','no','kod','code','index','sira']):
            id_cols.append(col); continue
        if any(k in cl for k in ['date','time','tarih','zaman','ay','month','year','yil','gun','day']):
            date_cols.append(col); continue
        if col in numeric_cols:
            measure_cols.append(col)
        else:
            group_cols.append(col)
    return {
        'numeric_columns': numeric_cols,
        'date_columns': date_cols,
        'identifier_columns': id_cols,
        'measure_columns': measure_cols,
        'grouping_columns': group_cols,
    }

def detect_dataset_context(df):
    cols = ' '.join(str(c).lower() for c in df.columns)
    if any(k in cols for k in ['price','revenue','sales','fiyat','satis','gelir','profit','cost','kar','amount','tutar']):
        return 'İş & Satış'
    if any(k in cols for k in ['patient','health','hasta','saglik','diagnosis','doktor','hospital']):
        return 'Sağlık'
    if any(k in cols for k in ['student','score','grade','ogrenci','not','sinav','ders','gpa']):
        return 'Eğitim'
    if any(k in cols for k in ['product','order','customer','urun','siparis','musteri','stock','kategori']):
        return 'E-Ticaret'
    if any(k in cols for k in ['country','city','region','ulke','sehir','bolge','population','nufus']):
        return 'Coğrafi'
    return 'Genel'

def detect_top_metrics(df, measure_cols):
    if not measure_cols:
        return []

    exclude_keywords = [
        'yanlis', 'yanlış', 'wrong', 'error', 'hata',
        'dogru', 'doğru', 'correct', 'id', '_id', 'index',
        'no', 'kod', 'code', 'sira', 'number'
    ]

    priority_keywords = [
        'net', 'puan', 'score', 'toplam', 'total',
        'gelir', 'kar', 'profit', 'revenue', 'satis',
        'fiyat', 'price', 'amount', 'tutar', 'maliyet',
        'ortalama', 'average', 'süre', 'sure', 'mesafe',
        'distance', 'miktar', 'quantity', 'weight', 'agirlik'
    ]

    priority_cols = [
        c for c in measure_cols
        if any(k in str(c).lower() for k in priority_keywords)
        and not any(k in str(c).lower() for k in exclude_keywords)
    ]

    filtered_cols = [
        c for c in measure_cols
        if not any(k in str(c).lower() for k in exclude_keywords)
    ]

    candidates = priority_cols or filtered_cols or measure_cols

    scores = {}
    for col in candidates:
        try:
            s = df[col].dropna()
            if len(s) == 0:
                continue
            mean = float(s.mean())
            std = float(s.std())
            scores[col] = (std / abs(mean)) if mean != 0 else 0
        except Exception:
            scores[col] = 0

    return sorted(scores, key=scores.get, reverse=True)[:3]

def detect_main_group(df, group_cols):
    if not group_cols: return None
    best, best_score = None, -1
    for col in group_cols:
        try:
            u = df[col].nunique()
            if 2 <= u <= 25:
                score = 1.0 / u
                if score > best_score:
                    best_score, best = score, col
        except Exception:
            pass
    return best or (group_cols[0] if group_cols else None)

def get_column_stats(df):
    stats = []
    for col in df.columns:
        s = df[col]
        nulls = int(s.isnull().sum())
        item = {
            'name': col,
            'dtype': str(s.dtype),
            'nulls': nulls,
            'null_pct': round(nulls / max(len(s), 1) * 100, 1),
            'unique': int(s.nunique()),
            'min': '—', 'max': '—', 'mean': '—',
        }
        if s.dtype in ['int64','float64','int32','float32']:
            try:
                item['min'] = round(float(s.min()), 2)
                item['max'] = round(float(s.max()), 2)
                item['mean'] = round(float(s.mean()), 2)
            except Exception:
                pass
        stats.append(item)
    return stats
