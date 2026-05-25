from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from datasets.models import Dataset
from dashboard.services.analyzer import (
    load_dataframe, get_basic_stats, detect_column_roles,
    detect_dataset_context, detect_top_metrics, detect_main_group, get_column_stats
)
from dashboard.services.insights import generate_insights
from dashboard.services.charts import generate_main_chart, generate_pie_chart, generate_second_chart
from dashboard.services.summary import generate_summary
from django.http import HttpResponse
from django.contrib import messages
import json


@login_required
def overview_dashboard(request):
    datasets = list(Dataset.objects.filter(user=request.user))
    total_rows = sum(d.row_count for d in datasets)
    total_cols = sum(d.column_count for d in datasets)
    avg_quality = round(sum(d.quality_score for d in datasets) / max(len(datasets), 1))
    high_quality = sum(1 for d in datasets if d.quality_score >= 85)
    mid_quality = sum(1 for d in datasets if 60 <= d.quality_score < 85)
    low_quality = sum(1 for d in datasets if d.quality_score < 60)
    cleaned_count = sum(1 for d in datasets if d.is_cleaned)
    chart_labels = json.dumps([d.title[:18] for d in datasets[:8]])
    chart_values = json.dumps([d.row_count for d in datasets[:8]])
    return render(request, 'dashboard/overview.html', {
        'datasets': datasets,
        'total_datasets': len(datasets),
        'total_rows': total_rows,
        'total_columns': total_cols,
        'avg_quality': avg_quality,
        'high_quality': high_quality,
        'mid_quality': mid_quality,
        'low_quality': low_quality,
        'cleaned_count': cleaned_count,
        'chart_labels': chart_labels,
        'chart_values': chart_values,
    })


@login_required
def dataset_dashboard(request, dataset_id):
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)
    other_datasets = Dataset.objects.filter(user=request.user).exclude(id=dataset_id)[:6]
    try:
        df = load_dataframe(dataset.file.path)
        stats = get_basic_stats(df)
        roles = detect_column_roles(df)
        context_type = detect_dataset_context(df)

        all_metrics = roles['measure_columns']
        all_groups = roles['grouping_columns']

        auto_metrics = detect_top_metrics(df, all_metrics)
        auto_group = detect_main_group(df, all_groups)

        selected_metric = request.GET.get('metric', auto_metrics[0] if auto_metrics else None)
        selected_group = request.GET.get('group', auto_group)

        if selected_metric not in all_metrics:
            selected_metric = auto_metrics[0] if auto_metrics else None
        if selected_group not in all_groups:
            selected_group = auto_group

        selected_metric2 = request.GET.get('metric2', None)
        if selected_metric2 == '' or selected_metric2 == 'none':
            selected_metric2 = None
        elif not selected_metric2 or selected_metric2 not in all_metrics or selected_metric2 == selected_metric:
            if 'metric2' not in request.GET:
                selected_metric2 = next((m for m in auto_metrics if m != selected_metric), None)
            else:
                selected_metric2 = None

        top_metrics = [selected_metric] + [m for m in auto_metrics if m != selected_metric]
        top_metrics = [m for m in top_metrics if m][:3]
        main_measure = selected_metric
        main_group = selected_group

        findings = generate_insights(
            df, top_metrics, roles['grouping_columns'], main_group,
            roles['date_columns'], stats['missing_values'], stats['duplicate_rows']
        )
        chart = generate_main_chart(df, main_measure, main_group, roles['date_columns'])
        pie = generate_pie_chart(df, main_group, main_measure)

        if selected_metric2:
            chart2 = generate_second_chart(df, [selected_metric, selected_metric2], main_group)
        else:
            chart2 = {'labels': '[]', 'values': '[]', 'values2': '[]', 'title': '—', 'm1': '', 'm2': '', 'chart2_type': 'bar'}

        summary = generate_summary(df, top_metrics, main_group, roles['date_columns'], stats)

        # Korelasyon matrisi
        numeric_df = df.select_dtypes(include=['number'])
        if len(numeric_df.columns) >= 2:
            corr_matrix = numeric_df.corr().round(2)
            corr_columns = list(corr_matrix.columns)
            corr_data = []
            for i, row in enumerate(corr_matrix.values.tolist()):
                for j, val in enumerate(row):
                    corr_data.append({'x': j, 'y': i, 'v': round(val, 2)})
            has_corr = True
            corr_columns_json = json.dumps(corr_columns)
            corr_data_json = json.dumps(corr_data)
        else:
            has_corr = False
            corr_columns_json = '[]'
            corr_data_json = '[]'

        # Regresyon verisi
        has_regression = False
        reg_data_json = '[]'
        reg_line_json = '[]'
        slope_r = intercept_r = r2 = 0
        reg_m1 = selected_metric
        reg_m2 = selected_metric2 if selected_metric2 else (auto_metrics[1] if len(auto_metrics) > 1 else None)

        if reg_m1 and reg_m2 and reg_m1 in df.columns and reg_m2 in df.columns:
            try:
                reg_df = df[[reg_m1, reg_m2]].dropna()
                if len(reg_df) >= 5:
                    x = reg_df[reg_m1].values
                    y = reg_df[reg_m2].values
                    x_mean = float(x.mean())
                    y_mean = float(y.mean())
                    slope = float(((x - x_mean) * (y - y_mean)).sum() / ((x - x_mean) ** 2).sum())
                    intercept = y_mean - slope * x_mean
                    r = float(reg_df[reg_m1].corr(reg_df[reg_m2]))
                    r2 = round(r ** 2, 3)
                    slope_r = round(slope, 4)
                    intercept_r = round(intercept, 4)
                    scatter_data = [{'x': round(float(xi), 2), 'y': round(float(yi), 2)} for xi, yi in zip(x, y)]
                    x_min, x_max = float(x.min()), float(x.max())
                    line_data = [
                        {'x': round(x_min, 2), 'y': round(slope * x_min + intercept, 2)},
                        {'x': round(x_max, 2), 'y': round(slope * x_max + intercept, 2)},
                    ]
                    has_regression = True
                    reg_data_json = json.dumps(scatter_data)
                    reg_line_json = json.dumps(line_data)
            except Exception:
                pass

        dataset.row_count = stats['rows']
        dataset.column_count = stats['columns']
        dataset.quality_score = stats['quality_score']
        dataset.context_type = context_type
        dataset.save()

        ctx = {
            'dataset': dataset,
            'other_datasets': other_datasets,
            'context_type': context_type,
            'stats': stats,
            'all_metrics': all_metrics,
            'all_groups': all_groups,
            'selected_metric': selected_metric,
            'selected_metric2': selected_metric2,
            'selected_group': selected_group,
            'top_metrics': top_metrics,
            'main_measure': main_measure,
            'main_group': main_group,
            'findings': findings,
            'summary': summary,
            'chart_labels': chart['labels'],
            'chart_values': chart['values'],
            'chart_type': chart['type'],
            'chart_title': chart['title'],
            'pie_labels': pie['labels'],
            'pie_values': pie['values'],
            'chart2_labels': chart2['labels'],
            'chart2_values': chart2['values'],
            'chart2_values2': chart2['values2'],
            'chart2_title': chart2['title'],
            'chart2_m1': chart2['m1'],
            'chart2_m2': chart2['m2'],
            'chart2_type': chart2.get('chart2_type', 'bar'),
            'has_corr': has_corr,
            'corr_columns': corr_columns_json,
            'corr_data': corr_data_json,
            'has_regression': has_regression,
            'reg_data': reg_data_json,
            'reg_line': reg_line_json,
            'reg_m1': reg_m1,
            'reg_m2': reg_m2 if has_regression else '',
            'reg_slope': slope_r,
            'reg_intercept': intercept_r,
            'reg_r2': r2,
        }

    except Exception as e:
        ctx = {'dataset': dataset, 'other_datasets': other_datasets, 'error': str(e)}
    return render(request, 'dashboard/analysis.html', ctx)


@login_required
def compare_datasets(request):
    datasets = Dataset.objects.filter(user=request.user)

    dataset1_id = request.GET.get('dataset1')
    dataset2_id = request.GET.get('dataset2')

    comparison = None
    dataset1 = None
    dataset2 = None
    error = None

    if dataset1_id and dataset2_id:
        try:
            dataset1 = get_object_or_404(Dataset, id=dataset1_id, user=request.user)
            dataset2 = get_object_or_404(Dataset, id=dataset2_id, user=request.user)

            df1 = load_dataframe(dataset1.file.path)
            df2 = load_dataframe(dataset2.file.path)

            cols1 = set(df1.columns)
            cols2 = set(df2.columns)
            common_cols = cols1.intersection(cols2)
            only_in_1 = cols1 - cols2
            only_in_2 = cols2 - cols1

            total_cols = len(cols1.union(cols2))
            compat_score = round(len(common_cols) / total_cols * 100) if total_cols > 0 else 0

            if not common_cols:
                error = 'Bu iki veri seti sağlıklı şekilde karşılaştırılamaz.'
            elif compat_score < 70:
                error = 'Bu iki veri seti sağlıklı şekilde karşılaştırılamaz.'
            else:
                stats1 = get_basic_stats(df1)
                stats2 = get_basic_stats(df2)

                numeric_common = [c for c in common_cols if
                                  c in df1.select_dtypes(include=['number']).columns and c in df2.select_dtypes(
                                      include=['number']).columns]

                metric_comparison = []
                for col in numeric_common[:6]:
                    m1 = round(float(df1[col].mean()), 2)
                    m2 = round(float(df2[col].mean()), 2)
                    diff = round(m2 - m1, 2)
                    diff_pct = round((m2 - m1) / abs(m1) * 100, 1) if m1 != 0 else 0
                    metric_comparison.append({
                        'col': col,
                        'm1': m1,
                        'm2': m2,
                        'diff': diff,
                        'diff_pct': diff_pct,
                        'direction': 'up' if diff > 0 else 'down' if diff < 0 else 'same',
                    })

                chart_cols = [m['col'] for m in metric_comparison]
                chart_vals1 = [m['m1'] for m in metric_comparison]
                chart_vals2 = [m['m2'] for m in metric_comparison]

                comparison = {
                    'common_cols': sorted(common_cols),
                    'only_in_1': sorted(only_in_1),
                    'only_in_2': sorted(only_in_2),
                    'compat_score': compat_score,
                    'stats1': stats1,
                    'stats2': stats2,
                    'metric_comparison': metric_comparison,
                    'chart_cols': json.dumps(chart_cols),
                    'chart_vals1': json.dumps(chart_vals1),
                    'chart_vals2': json.dumps(chart_vals2),
                }

        except Exception as e:
            error = str(e)

    return render(request, 'dashboard/compare.html', {
        'datasets': datasets,
        'dataset1': dataset1,
        'dataset2': dataset2,
        'comparison': comparison,
        'error': error,
        'dataset1_id': dataset1_id,
        'dataset2_id': dataset2_id,
    })


@login_required
def export_pdf(request, dataset_id):
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)
    try:
        df = load_dataframe(dataset.file.path)
        stats = get_basic_stats(df)
        roles = detect_column_roles(df)
        context_type = detect_dataset_context(df)

        all_metrics = roles['measure_columns']
        all_groups = roles['grouping_columns']
        auto_metrics = detect_top_metrics(df, all_metrics)
        auto_group = detect_main_group(df, all_groups)

        selected_metric = request.GET.get('metric', auto_metrics[0] if auto_metrics else None)
        selected_group = request.GET.get('group', auto_group)
        selected_metric2 = request.GET.get('metric2', None)
        if selected_metric2 in ('', 'none', None):
            selected_metric2 = None

        if selected_metric not in all_metrics:
            selected_metric = auto_metrics[0] if auto_metrics else None
        if selected_group not in all_groups:
            selected_group = auto_group
        if selected_metric2 and selected_metric2 not in all_metrics:
            selected_metric2 = None

        main_measure = selected_metric
        main_group = selected_group

        # Kullanıcının seçtiği metric2, yoksa otomatik ikinci metrik
        second_metric = selected_metric2 if (selected_metric2 and selected_metric2 != main_measure) else next((m for m in auto_metrics if m != main_measure), None)

        top_metrics = [main_measure] + ([second_metric] if second_metric else []) + [m for m in auto_metrics if m != main_measure and m != second_metric]
        top_metrics = [m for m in top_metrics if m][:3]

        findings = generate_insights(
            df, top_metrics, roles['grouping_columns'], main_group,
            roles['date_columns'], stats['missing_values'], stats['duplicate_rows']
        )[:6]

        summary = generate_summary(df, top_metrics, main_group, roles['date_columns'], stats)
        col_stats = get_column_stats(df)
        chart = generate_main_chart(df, main_measure, main_group, roles['date_columns'])
        pie = generate_pie_chart(df, main_group, main_measure)
        chart2 = generate_second_chart(df, top_metrics, main_group)

        # Regresyon hesapla
        reg_data_pdf = '[]'
        reg_line_pdf = '[]'
        reg_m2_pdf = second_metric
        if main_measure and reg_m2_pdf and main_measure in df.columns and reg_m2_pdf in df.columns:
            try:
                reg_df = df[[main_measure, reg_m2_pdf]].dropna()
                if len(reg_df) >= 5:
                    x = reg_df[main_measure].values
                    y = reg_df[reg_m2_pdf].values
                    x_mean, y_mean = float(x.mean()), float(y.mean())
                    slope = float(((x - x_mean) * (y - y_mean)).sum() / ((x - x_mean) ** 2).sum())
                    intercept = y_mean - slope * x_mean
                    scatter = [{'x': round(float(xi), 2), 'y': round(float(yi), 2)} for xi, yi in zip(x, y)]
                    x_min, x_max = float(x.min()), float(x.max())
                    line = [
                        {'x': round(x_min, 2), 'y': round(slope * x_min + intercept, 2)},
                        {'x': round(x_max, 2), 'y': round(slope * x_max + intercept, 2)},
                    ]
                    reg_data_pdf = json.dumps(scatter)
                    reg_line_pdf = json.dumps(line)
            except Exception:
                pass

        ctx = {
            'dataset': dataset,
            'stats': stats,
            'context_type': context_type,
            'top_metrics': top_metrics,
            'findings': findings,
            'summary': summary,
            'col_stats': [c for c in col_stats if c['mean'] != '—'],
            'chart_labels': chart['labels'],
            'chart_values': chart['values'],
            'chart_type': chart['type'],
            'chart_title': chart['title'],
            'pie_labels': pie['labels'],
            'pie_values': pie['values'],
            'chart2_labels': chart2['labels'],
            'chart2_values': chart2['values'],
            'chart2_values2': chart2['values2'],
            'chart2_title': chart2['title'],
            'chart2_m1': chart2['m1'],
            'chart2_m2': chart2['m2'],
            'reg_data': reg_data_pdf,
            'reg_line': reg_line_pdf,
        }

    except Exception as e:
        ctx = {'dataset': dataset, 'error': str(e)}

    return render(request, 'dashboard/pdf_report.html', ctx)


@login_required
def clean_list(request):
    datasets = list(Dataset.objects.filter(user=request.user).order_by('quality_score'))
    yuksek = sum(1 for d in datasets if d.quality_score >= 85)
    orta = sum(1 for d in datasets if 60 <= d.quality_score < 85)
    dusuk = sum(1 for d in datasets if d.quality_score < 60)
    return render(request, 'dashboard/clean_list.html', {
        'datasets': datasets,
        'yuksek_count': yuksek,
        'orta_count': orta,
        'dusuk_count': dusuk,
    })


@login_required
def analyses_list(request):
    datasets = Dataset.objects.filter(user=request.user)
    return render(request, 'dashboard/analyses.html', {'datasets': datasets})