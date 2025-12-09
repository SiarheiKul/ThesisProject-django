# Ревью проекта ThesisProject-django

**Автор:** Siarhei Kul  
**Дата ревью:** 9 декабря 2025  
**Ветка:** Tasks1  

---

## 📋 Общая информация о проекте

**Название:** Document Control System (Система контроля документов)  
**Технологии:** Django 6.0, Celery 5.6, Redis, PostgreSQL  
**Цель проекта:** Веб-приложение для отслеживания документов с автоматическим уведомлением о приближающихся сроках пересмотра.

---

## ⚠️ КРИТИЧЕСКИЕ ОШИБКИ

### 1. **Отсутствие функционала отправки email-уведомлений** ❌ КРИТИЧНО
**Проблема:** В README.md указано, что приложение "автоматически отправляет электронные письма пользователю", но в коде полностью отсутствует:
- Настройки SMTP в `settings.py` (EMAIL_HOST, EMAIL_PORT, EMAIL_HOST_USER, etc.)
- Импорт и использование `send_mail` или `EmailMessage`
- Код отправки email в Celery task `check_review_dates()`

**Текущее состояние:** Функция `check_review_dates()` только формирует строку с документами и возвращает её, но никуда не отправляет.

**Рекомендация:**
```python
# В settings.py добавить:
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = env('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = env('EMAIL_PORT', default=587)
EMAIL_USE_TLS = True
EMAIL_HOST_USER = env('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD')
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL')

# В tasks.py изменить:
from django.core.mail import send_mail
from django.conf import settings

@shared_task
def check_review_dates():
    documents_to_review = Document.objects.filter(
        review_start_date__lte=datetime.date.today()
    )
    
    if not documents_to_review.exists():
        return "Нет документов для пересмотра"
    
    documents_review = ""
    for doc in documents_to_review:
        documents_review += f"{doc.type} {doc.code} \"{doc.name}\"\n"
    
    message = f"Документы требующие пересмотра:\n{documents_review}"
    
    send_mail(
        subject='Уведомление о пересмотре документов',
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[env('NOTIFICATION_EMAIL')],
        fail_silently=False,
    )
    
    return message
```

---

### 2. **Отсутствие файла .env и примера конфигурации** ❌ КРИТИЧНО
**Проблема:** 
- Файл `.env` отсутствует в репозитории (правильно), но нет файла `.env.example`
- Невозможно понять, какие переменные окружения нужны для запуска проекта
- В README указано "создать файл .env", но не указаны необходимые переменные

**Рекомендация:** Создать файл `.env.example`:
```env
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=True

# Database Settings
DB_HOST=localhost
DB_PORT=5432
USER=your_db_user
PASSWORD=your_db_password

# Email Settings (для отправки уведомлений)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@doccontrol.com
NOTIFICATION_EMAIL=admin@doccontrol.com

# Redis Settings (если нужна настройка)
REDIS_HOST=localhost
REDIS_PORT=6379
```

---

### 3. **Отсутствие обработки исключений** ❌ КРИТИЧНО

**Проблема:** Во views.py используются методы `.get()` без обработки исключений:
```python
def edit_document(request, pk):
    document = Document.objects.get(pk=pk)  # Может вызвать DoesNotExist
```

**Последствия:** 
- При попытке получить несуществующий документ возникнет 500 ошибка
- Плохой UX - пользователь видит техническую ошибку

**Рекомендация:**
```python
from django.shortcuts import get_object_or_404

def edit_document(request, pk):
    document = get_object_or_404(Document, pk=pk)
    # ... остальной код

def delete_document(request, pk):
    document = get_object_or_404(Document, pk=pk)
    # ... остальной код
```

---

### 4. **Отсутствие тестов** ❌ КРИТИЧНО

**Проблема:** Файл `tests.py` содержит только импорт TestCase, но нет ни одного теста.

**Что должно быть протестировано:**
- Модели (создание документов, автоматический расчет `review_start_date`)
- Views (CRUD операции, пагинация)
- Forms (валидация данных)
- Celery tasks (проверка логики отправки уведомлений)

**Рекомендация:**
```python
from django.test import TestCase, Client
from django.urls import reverse
from .models import Document
import datetime

class DocumentModelTest(TestCase):
    def test_review_start_date_calculation(self):
        """Проверка автоматического расчета даты начала пересмотра"""
        doc = Document.objects.create(
            type="ГОСТ",
            name="Тестовый документ",
            code="ГОСТ 12345",
            input_date=datetime.date(2024, 1, 1),
            expiration_date=datetime.date(2025, 1, 1),
            time_for_revision=30
        )
        expected_date = datetime.date(2025, 1, 1) - datetime.timedelta(days=30)
        self.assertEqual(doc.review_start_date, expected_date)
    
    def test_unique_constraints(self):
        """Проверка уникальности названия и кода"""
        Document.objects.create(
            type="ГОСТ",
            name="Документ 1",
            code="CODE001",
            expiration_date=datetime.date.today()
        )
        with self.assertRaises(Exception):
            Document.objects.create(
                type="ГОСТ",
                name="Документ 1",  # Дубликат
                code="CODE002",
                expiration_date=datetime.date.today()
            )

class DocumentViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.document = Document.objects.create(
            type="ГОСТ",
            name="Тест",
            code="TEST001",
            expiration_date=datetime.date.today()
        )
    
    def test_index_view(self):
        """Проверка главной страницы"""
        response = self.client.get(reverse('index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Тест")
    
    def test_add_document_view(self):
        """Проверка добавления документа"""
        response = self.client.post(reverse('add_document'), {
            'type': 'ISO',
            'name': 'Новый документ',
            'code': 'ISO9001',
            'input_date': '2024-01-01',
            'expiration_date': '2025-01-01',
            'time_for_revision': 30
        })
        self.assertEqual(response.status_code, 302)  # Redirect
        self.assertTrue(Document.objects.filter(code='ISO9001').exists())
```

---

## ⚠️ ВАЖНЫЕ ПРОБЛЕМЫ

### 5. **Использование устаревшей/нестабильной версии Django** ⚠️

**Проблема:** В requirements.txt указан `Django==6.0`, что является проблемой:
- Django 6.0 ещё не вышел (текущая стабильная версия - Django 5.1)
- Это может быть опечатка или использование alpha/beta версии

**Рекомендация:** Использовать стабильную версию:
```
Django==5.1.3
```

---

### 6. **Проблемы безопасности в settings.py** ⚠️

**Проблемы:**
1. `DEBUG = env("DEBUG", default="False")` - строка "False" интерпретируется как True
2. `ALLOWED_HOSTS = []` - пустой список не позволит запустить приложение с DEBUG=False
3. Отсутствие `SECURE_*` настроек для production

**Рекомендация:**
```python
# Правильное чтение булевых значений
DEBUG = env.bool("DEBUG", default=False)

# ALLOWED_HOSTS
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=['localhost', '127.0.0.1'])

# Настройки безопасности для production
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
```

---

### 7. **Неоптимальная логика в модели** ⚠️

**Проблема:** Метод `save()` пересчитывает `review_start_date` только если поле пустое:
```python
def save(self, *args, **kwargs):
    if not self.review_start_date:
        self.review_start_date = self.expiration_date - datetime.timedelta(
            days=self.time_for_revision
        )
    super().save(*args, **kwargs)
```

**Последствие:** При изменении `expiration_date` или `time_for_revision` дата не пересчитывается автоматически.

**Рекомендация:**
```python
def save(self, *args, **kwargs):
    # Всегда пересчитываем, если есть expiration_date
    if self.expiration_date:
        self.review_start_date = self.expiration_date - datetime.timedelta(
            days=self.time_for_revision
        )
    super().save(*args, **kwargs)
```

---

### 8. **Отсутствие валидации данных** ⚠️

**Проблемы:**
1. Не проверяется, что `expiration_date` > `input_date`
2. Не проверяется, что `time_for_revision` не больше разницы между датами
3. Нет ограничения на минимальное/максимальное значение `time_for_revision`

**Рекомендация:** Добавить валидацию в модель:
```python
from django.core.exceptions import ValidationError

class Document(models.Model):
    # ... поля ...
    
    def clean(self):
        if self.input_date and self.expiration_date:
            if self.expiration_date <= self.input_date:
                raise ValidationError({
                    'expiration_date': 'Срок окончания должен быть позже даты ввода'
                })
            
            date_diff = (self.expiration_date - self.input_date).days
            if self.time_for_revision > date_diff:
                raise ValidationError({
                    'time_for_revision': f'Период пересмотра не может быть больше {date_diff} дней'
                })
        
        if self.time_for_revision < 1:
            raise ValidationError({
                'time_for_revision': 'Период пересмотра должен быть положительным числом'
            })
```

---

### 9. **Проблемы с UI/UX** ⚠️

**Проблемы в шаблонах:**
1. В `index.html` используются вложенные теги `<a>` и `<button>`, что неправильно:
```html
<a href="{% url 'edit_document' document.id %}" class="btn btn-warning btn-sm">
    <button type="submit" class="btn btn-danger">Редактировать</button>
</a>
```
2. Классы Bootstrap используются, но сам Bootstrap не подключен
3. Отсутствует базовый шаблон (base.html) - код дублируется
4. В `add_document.html` используется `{% block content %}` без определения базового шаблона

**Рекомендация:**
```html
<!-- templates/base.html -->
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}Document Control{% endblock %}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    {% block extra_css %}{% endblock %}
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container">
            <a class="navbar-brand" href="{% url 'index' %}">DocControl</a>
            <div class="navbar-nav">
                <a class="nav-link" href="{% url 'index' %}">Все документы</a>
                <a class="nav-link" href="{% url 'check_documents' %}">Требуют пересмотра</a>
                <a class="nav-link" href="{% url 'add_document' %}">Добавить</a>
            </div>
        </div>
    </nav>
    
    <div class="container mt-4">
        {% block content %}{% endblock %}
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>

<!-- Кнопки исправить на: -->
<a href="{% url 'edit_document' document.id %}" class="btn btn-warning btn-sm">Редактировать</a>
<a href="{% url 'delete_document' document.id %}" class="btn btn-danger btn-sm">Удалить</a>
```

---

### 10. **Отсутствие логирования** ⚠️

**Проблема:** Нет логирования ошибок и важных событий (запуск задач Celery, отправка email, ошибки БД).

**Рекомендация:** Добавить в settings.py:
```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs/django.log',
            'formatter': 'verbose',
        },
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file', 'console'],
            'level': 'INFO',
            'propagate': True,
        },
        'document': {
            'handlers': ['file', 'console'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}
```

И использовать в коде:
```python
import logging
logger = logging.getLogger(__name__)

@shared_task
def check_review_dates():
    logger.info("Запуск проверки документов для пересмотра")
    try:
        # ... логика ...
        logger.info(f"Найдено {count} документов для пересмотра")
        return message
    except Exception as e:
        logger.error(f"Ошибка при проверке документов: {e}", exc_info=True)
        raise
```

---

## 💡 РЕКОМЕНДАЦИИ ПО УЛУЧШЕНИЮ

### 11. **Добавить Docker поддержку** 💡

**Рекомендация:** Создать `Dockerfile` и `docker-compose.yml` для упрощения развёртывания:

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY doccontrol/ .

CMD ["gunicorn", "doccontrol.wsgi:application", "--bind", "0.0.0.0:8000"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  db:
    image: postgres:15
    environment:
      POSTGRES_DB: djangodocbd
      POSTGRES_USER: docuser
      POSTGRES_PASSWORD: docpassword
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  web:
    build: .
    command: python manage.py runserver 0.0.0.0:8000
    volumes:
      - ./doccontrol:/app
    ports:
      - "8000:8000"
    depends_on:
      - db
      - redis
    env_file:
      - .env

  celery:
    build: .
    command: celery -A doccontrol worker -l INFO --pool=solo
    volumes:
      - ./doccontrol:/app
    depends_on:
      - db
      - redis
    env_file:
      - .env

  celery-beat:
    build: .
    command: celery -A doccontrol beat -l INFO
    volumes:
      - ./doccontrol:/app
    depends_on:
      - db
      - redis
    env_file:
      - .env

volumes:
  postgres_data:
```

---

### 12. **Улучшить структуру проекта** 💡

**Проблема:** Каталог `screenshots/` находится внутри `doccontrol/` вместе с кодом.

**Рекомендация:**
```
ThesisProject-django/
├── doccontrol/          # Django project
│   ├── doccontrol/
│   ├── document/
│   └── manage.py
├── docs/                # Документация
│   ├── screenshots/
│   ├── architecture.md
│   └── setup.md
├── docker/              # Docker конфигурация
├── requirements/
│   ├── base.txt
│   ├── dev.txt
│   └── prod.txt
├── .env.example
├── docker-compose.yml
├── Dockerfile
└── README.md
```

---

### 13. **Добавить пользователей и права доступа** 💡

**Рекомендация:** Реализовать систему пользователей с разными ролями:
- Администратор: полный доступ
- Менеджер документов: CRUD документов
- Наблюдатель: только просмотр

```python
from django.contrib.auth.decorators import login_required, permission_required

@login_required
@permission_required('document.add_document', raise_exception=True)
def add_document(request):
    # ...
```

---

### 14. **Добавить API для интеграции** 💡

**Рекомендация:** Использовать Django REST Framework для создания API:
```bash
pip install djangorestframework
```

```python
# serializers.py
from rest_framework import serializers
from .models import Document

class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = '__all__'

# api_views.py
from rest_framework import viewsets
from .models import Document
from .serializers import DocumentSerializer

class DocumentViewSet(viewsets.ModelViewSet):
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer
```

---

### 15. **Улучшить README** 💡

**Проблемы:**
- Опечатки (docontrol вместо doccontrol, celeru вместо celery)
- Недостаточно информации о настройке БД
- Нет информации о создании суперпользователя
- Нет troubleshooting секции

**Рекомендация:** Переписать README с пошаговой инструкцией:

```markdown
## Установка и запуск

### 1. Клонирование репозитория
```bash
git clone https://github.com/SiarheiKul/ThesisProject-django.git
cd ThesisProject-django
```

### 2. Создание виртуального окружения
```bash
python -m venv venv
source venv/bin/activate  # для Linux/Mac
venv\Scripts\activate     # для Windows
```

### 3. Установка зависимостей
```bash
pip install -r requirements.txt
```

### 4. Настройка базы данных PostgreSQL
```bash
# Создать базу данных
createdb djangodocbd

# Или через psql
psql -U postgres
CREATE DATABASE djangodocbd;
CREATE USER docuser WITH PASSWORD 'password';
GRANT ALL PRIVILEGES ON DATABASE djangodocbd TO docuser;
```

### 5. Настройка переменных окружения
```bash
cp .env.example .env
# Отредактировать .env файл
```

### 6. Применение миграций
```bash
cd doccontrol
python manage.py migrate
```

### 7. Создание суперпользователя
```bash
python manage.py createsuperuser
```

### 8. Запуск проекта
```bash
# Терминал 1: Redis
redis-server

# Терминал 2: Celery Worker
celery -A doccontrol worker -l INFO --pool=solo

# Терминал 3: Celery Beat
celery -A doccontrol beat -l INFO

# Терминал 4: Django
python manage.py runserver
```

### Troubleshooting

**Проблема:** Redis connection refused
**Решение:** Убедитесь, что Redis запущен: `redis-cli ping`

**Проблема:** Database connection error
**Решение:** Проверьте настройки в .env файле
```

---

### 16. **Оптимизация запросов к БД** 💡

**Проблема:** В `check_documents` view может быть N+1 проблема при большом количестве документов.

**Рекомендация:**
```python
def check_documents(request):
    # Добавить select_related/prefetch_related если будут связи
    expiring_docs = Document.objects.filter(
        review_start_date__lte=timezone.now()
    ).order_by('expiration_date')  # Сортировка по важности
    
    # Добавить пагинацию
    paginator = Paginator(expiring_docs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, "check_documents.html", {"page_obj": page_obj})
```

---

### 17. **Добавить CI/CD** 💡

**Рекомендация:** Создать `.github/workflows/django.yml`:
```yaml
name: Django CI

on:
  push:
    branches: [ main, Tasks1 ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_DB: test_db
          POSTGRES_USER: test_user
          POSTGRES_PASSWORD: test_password
        ports:
          - 5432:5432
        options: --health-cmd pg_isready --health-interval 10s
      
      redis:
        image: redis:7
        ports:
          - 6379:6379

    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
    
    - name: Run linting
      run: |
        flake8 doccontrol --max-line-length=120
        black --check doccontrol
    
    - name: Run tests
      env:
        SECRET_KEY: test-secret-key
        DEBUG: True
        DB_HOST: localhost
        USER: test_user
        PASSWORD: test_password
      run: |
        cd doccontrol
        python manage.py test
```

---

## 📊 ОЦЕНКА ПРОЕКТА

### Положительные стороны ✅
1. **Правильная структура Django проекта** - разделение на приложения
2. **Использование Celery для асинхронных задач** - современный подход
3. **Использование переменных окружения** - безопасность
4. **Правильная настройка Celery** - правильный импорт в `__init__.py`
5. **Наличие пагинации** - хороший UX для больших списков
6. **Автоматический расчет дат** - уменьшает вероятность ошибок
7. **Использование уникальных ограничений** в моделях
8. **Наличие Django Admin** - удобство администрирования
9. **Хорошо структурированный README** с описанием проекта

### Критические недостатки ❌
1. Основной функционал (отправка email) не реализован
2. Отсутствие тестов
3. Отсутствие обработки исключений
4. Проблемы безопасности
5. Отсутствие .env.example файла

### Статистика качества кода

| Критерий | Оценка | Комментарий |
|----------|--------|-------------|
| **Функциональность** | 4/10 | Основной функционал не работает |
| **Архитектура** | 7/10 | Структура проекта хорошая |
| **Безопасность** | 4/10 | Критические проблемы в settings.py |
| **Тестирование** | 0/10 | Тесты отсутствуют |
| **Документация** | 6/10 | README хороший, но есть опечатки и неточности |
| **Код-стиль** | 6/10 | В целом чистый код, но есть проблемы |
| **UX/UI** | 5/10 | Базовый функционал есть, но много проблем |
| **Производительность** | 7/10 | Потенциальные проблемы при больших данных |

---

## 🎯 ИТОГОВАЯ ОЦЕНКА

### ❌ **Проект НЕ ГОТОВ как учебный и демонстрационный в текущем виде**

### Обоснование:

**Критические причины:**
1. **Основной заявленный функционал не работает** - отправка email-уведомлений отсутствует полностью
2. **Невозможно запустить без дополнительной информации** - нет .env.example
3. **Отсутствие тестов** - недопустимо даже для учебного проекта
4. **Проблемы безопасности** - может привести к реальным проблемам при развёртывании

### Что нужно исправить для принятия проекта:

#### Минимальные требования (ОБЯЗАТЕЛЬНО):
1. ✅ Реализовать отправку email-уведомлений в Celery task
2. ✅ Создать .env.example с описанием всех переменных
3. ✅ Добавить обработку исключений (get_object_or_404)
4. ✅ Исправить проблемы безопасности в settings.py (DEBUG parsing, ALLOWED_HOSTS)
5. ✅ Написать минимум 10 тестов (модели, views, tasks)
6. ✅ Исправить HTML-шаблоны (убрать вложенные кнопки, подключить Bootstrap)
7. ✅ Исправить опечатки в README
8. ✅ Добавить валидацию в модель Document

#### Желательно (для "отлично"):
1. 📝 Добавить Docker поддержку
2. 📝 Добавить логирование
3. 📝 Создать API с DRF
4. 📝 Добавить систему пользователей
5. 📝 Добавить CI/CD pipeline

---

## 📈 ПЛАН ДОРАБОТКИ

### Фаза 1: Критические исправления (2-3 дня)
- [ ] Реализовать email-функционал
- [ ] Создать .env.example
- [ ] Добавить обработку исключений
- [ ] Исправить settings.py
- [ ] Написать базовые тесты

### Фаза 2: Улучшение качества (2-3 дня)
- [ ] Исправить шаблоны
- [ ] Добавить валидацию
- [ ] Добавить логирование
- [ ] Улучшить README
- [ ] Покрыть тестами 80%+ кода

### Фаза 3: Дополнительные улучшения (опционально)
- [ ] Docker
- [ ] API
- [ ] CI/CD
- [ ] Система пользователей

---

## 💬 ЗАКЛЮЧЕНИЕ

Проект демонстрирует **понимание основ Django и Celery**, правильную структуру приложения и хороший выбор технологий. Однако **критические недостатки** делают его непригодным для демонстрации в текущем виде.

**Основная проблема:** заявленный функционал (автоматическая отправка email) полностью отсутствует, что фактически означает, что проект не выполняет свою основную задачу.

После исправления критических ошибок и добавления минимально необходимых тестов проект может быть принят как **учебный демонстрационный проект** с оценкой **"хорошо" (7/10)**.

Для оценки **"отлично" (9/10)** необходимо также выполнить рекомендации из раздела "Желательно".

---

**Рецензент:** AI Code Reviewer  
**Дата:** 9 декабря 2025
