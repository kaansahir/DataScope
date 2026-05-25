from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
import pandas as pd
import io
from .forms import DatasetUploadForm
from .models import Dataset
from dashboard.services.analyzer import load_dataframe, get_basic_stats, detect_dataset_context


@login_required
def upload_dataset(request):
    if request.method == 'POST':
        form = DatasetUploadForm(request.POST, request.FILES)
        if form.is_valid():
            dataset = form.save(commit=False)
            dataset.user = request.user
            dataset.save()
            try:
                df = load_dataframe(dataset.file.path)
                stats = get_basic_stats(df)
                dataset.row_count = stats['rows']
                dataset.column_count = stats['columns']
                dataset.quality_score = stats['quality_score']
                dataset.context_type = detect_dataset_context(df)
                dataset.save()
            except Exception:
                pass
            messages.success(request, f'"{dataset.title}" yüklendi. Analiz hazırlanıyor...')
            return redirect('dataset_dashboard', dataset_id=dataset.id)
    else:
        form = DatasetUploadForm()
    return render(request, 'datasets/upload.html', {'form': form})


@login_required
def dataset_list(request):
    datasets = Dataset.objects.filter(user=request.user)
    total_rows = sum(d.row_count for d in datasets)
    return render(request, 'datasets/list.html', {'datasets': datasets, 'total_rows': total_rows})


@login_required
def delete_dataset(request, dataset_id):
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)
    if request.method == 'POST':
        name = dataset.title
        try:
            dataset.file.delete(save=False)
        except Exception:
            pass
        dataset.delete()
        messages.success(request, f'"{name}" silindi.')
    return redirect('dataset_list')


@login_required
def dataset_detail(request, dataset_id):
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)
    try:
        from dashboard.services.analyzer import get_column_stats, detect_column_roles
        df = load_dataframe(dataset.file.path)
        stats = get_basic_stats(df)
        col_stats = get_column_stats(df)
        roles = detect_column_roles(df)
        preview_headers = list(df.columns)
        preview_rows = df.head(10).fillna('—').values.tolist()
        ctx = {
            'dataset': dataset,
            'stats': stats,
            'col_stats': col_stats,
            'roles': roles,
            'preview_headers': preview_headers,
            'preview_rows': preview_rows,
        }
    except Exception as e:
        ctx = {'dataset': dataset, 'error': str(e)}
    return render(request, 'datasets/detail.html', ctx)


@login_required
def clean_dataset(request, dataset_id):
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)
    try:
        from dashboard.services.analyzer import get_column_stats
        df = load_dataframe(dataset.file.path)
        stats = get_basic_stats(df)
        col_stats = get_column_stats(df)
        ctx = {
            'dataset': dataset,
            'stats': stats,
            'col_stats': col_stats,
            'numeric_cols': df.select_dtypes(include=['number']).columns.tolist(),
            'all_cols': list(df.columns),
        }
    except Exception as e:
        ctx = {'dataset': dataset, 'error': str(e)}
    return render(request, 'datasets/clean.html', ctx)


@login_required
def apply_cleaning(request, dataset_id):
    if request.method != 'POST':
        return redirect('clean_dataset', dataset_id=dataset_id)

    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)

    try:
        df = load_dataframe(dataset.file.path)

        remove_duplicates = request.POST.get('remove_duplicates')
        fill_method = request.POST.get('fill_method')

        if remove_duplicates:
            df = df.drop_duplicates()

        if fill_method == 'mean':
            df = df.fillna(df.mean(numeric_only=True))
        elif fill_method == 'median':
            df = df.fillna(df.median(numeric_only=True))
        elif fill_method == 'mode':
            df = df.fillna(df.mode().iloc[0])
        elif fill_method == 'drop':
            df = df.dropna()

        buffer = io.StringIO()
        df.to_csv(buffer, index=False, encoding='utf-8')
        buffer.seek(0)

        response = HttpResponse(buffer.getvalue(), content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{dataset.title}_temizlenmis.csv"'
        return response

    except Exception as e:
        messages.error(request, f'Hata: {str(e)}')
        return redirect('clean_dataset', dataset_id=dataset_id)


@login_required
def save_cleaned_dataset(request, dataset_id):
    if request.method != 'POST':
        return redirect('clean_dataset', dataset_id=dataset_id)

    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)

    try:
        df = load_dataframe(dataset.file.path)

        remove_duplicates = request.POST.get('remove_duplicates')
        fill_method = request.POST.get('fill_method')

        if remove_duplicates:
            df = df.drop_duplicates()

        if fill_method == 'mean':
            df = df.fillna(df.mean(numeric_only=True))
        elif fill_method == 'median':
            df = df.fillna(df.median(numeric_only=True))
        elif fill_method == 'mode':
            df = df.fillna(df.mode().iloc[0])
        elif fill_method == 'drop':
            df = df.dropna()

        from django.core.files.base import ContentFile
        buffer = io.StringIO()
        df.to_csv(buffer, index=False, encoding='utf-8')
        buffer.seek(0)

        new_title = f"{dataset.title}"
        file_content = ContentFile(buffer.getvalue().encode('utf-8'))
        file_name = f"{dataset.title}_temizlenmis.csv"

        # Temizleme notunu oluştur
        notes = []
        if remove_duplicates:
            notes.append('Tekrarlı (duplicate) değerler silindi')
        if fill_method == 'mean':
            notes.append('Eksik değerler ortalama ile dolduruldu')
        elif fill_method == 'median':
            notes.append('Eksik değerler medyan ile dolduruldu')
        elif fill_method == 'mode':
            notes.append('Eksik değerler mod ile dolduruldu')
        elif fill_method == 'drop':
            notes.append('Eksik satırlar silindi')
        cleaning_note = ' · '.join(notes) if notes else 'Temizleme uygulandı'

        new_dataset = Dataset(user=request.user, title=new_title, is_cleaned=True, cleaning_note=cleaning_note)
        new_dataset.file.save(file_name, file_content, save=False)
        new_dataset.save()

        stats = get_basic_stats(df)
        new_dataset.row_count = stats['rows']
        new_dataset.column_count = stats['columns']
        new_dataset.quality_score = stats['quality_score']
        new_dataset.context_type = detect_dataset_context(df)
        new_dataset.save()

        messages.success(request, f'"{new_title}" datasetlerinize kaydedildi.')
        return redirect('dataset_dashboard', dataset_id=new_dataset.id)

    except Exception as e:
        messages.error(request, f'Hata: {str(e)}')
        return redirect('clean_dataset', dataset_id=dataset_id)