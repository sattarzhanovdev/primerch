
## Stack: FastAPI + Rendering Engine + Web Integration

## 1. Project Overview

Разработка полноценной онлайн-системы визуализации товаров с возможностью нанесения пользовательских логотипов и дизайнов на продукцию Заказчика в интерактивном режиме.

Система предназначена для:

* отображения товаров каталога;
* выбора цветовых и материальных вариантов;
* загрузки и размещения логотипов;
* редактирования параметров нанесения;
* генерации превью и экспортируемых материалов;
* сохранения пользовательских дизайнов;
* передачи итоговой конфигурации в заказ;
* интеграции в карточку товара сайта Заказчика.

Проект должен покрывать как базовую визуализацию товара с логотипом, так и расширенные функции, указанные в приложении: поворот и свободное перемещение логотипа, экспорт результата, история дизайнов, мобильная оптимизация, аналитика и передача дизайна в заказ.  

---

## 2. Business Goal

Цель системы:

* упростить клиенту выбор товара и варианта брендирования;
* повысить конверсию карточки товара;
* сократить количество согласований вручную;
* обеспечить передачу параметров брендирования в бизнес-процессы Заказчика;
* создать расширяемую платформу, в которую можно добавлять новые товары без изменения архитектуры.  

---

## 3. Functional Scope

### 3.1 Product Visualization

Система должна обеспечивать:

* отображение 2D-моделей товаров;
* поддержку нескольких категорий товаров: текстиль, кружки, сумки и др.;
* поддержку вариантов цвета;
* поддержку вариантов материала;
* фронтальный вид товара;
* архитектурную готовность к добавлению новых ракурсов в будущем. 

### 3.2 Logo Placement

Система должна поддерживать:

* предустановленные зоны нанесения;
* загрузку логотипов в форматах JPG, PNG, SVG;
* ограничение размера файлов;
* масштабирование;
* отражение;
* свободное перемещение;
* поворот;
* realtime preview при изменении параметров.  

### 3.3 User Interaction

Система должна позволять:

* загружать логотип;
* выбирать товар;
* выбирать цвет и материал;
* выбирать зону нанесения;
* редактировать позицию и размер;
* сохранять текущую конфигурацию;
* открывать сохранённый дизайн повторно;
* делиться ссылкой;
* использовать дизайн повторно при новом заказе.  

### 3.4 Output and Commerce

Система должна обеспечивать:

* экспорт результата в PNG;
* экспорт результата в PDF;
* генерацию коммерческого предложения;
* передачу конфигурации в заказ;
* связь с SKU товара;
* передачу параметров выбранного товара в сайт или ecommerce backend. 

### 3.5 Analytics and Reuse

Система должна включать:

* историю дизайнов;
* переиспользование ранее созданных конфигураций;
* сбор аналитики использования;
* отслеживание популярных товаров, цветов, зон нанесения и типов загружаемых файлов. 

### 3.6 Mobile and Browser Support

Система должна работать:

* в Chrome, Safari, Firefox, Edge;
* на iOS и Android;
* в адаптивном формате;
* с отдельной оптимизацией UI под мобильный сценарий. 

---

## 4. Technical Positioning

Проект реализуется как **модульная backend-first система** на FastAPI с выделенным движком рендеринга и отдельным web UI.

### Основные слои:

1. **FastAPI Backend** — API, бизнес-логика, авторизация, интеграция, хранение конфигураций.
2. **Rendering Engine** — обработка изображений, наложение логотипа, экспорт.
3. **Storage Layer** — шаблоны, логотипы, результаты, конфиги зон.
4. **Admin / Content Layer** — управление товарами, шаблонами, зонами, материалами.
5. **Frontend UI** — web-интерфейс примерочной.
6. **Analytics Layer** — события, usage tracking, conversion insights.

---

## 5. Recommended Tech Stack

### Backend

* Python 3.11+
* FastAPI
* Uvicorn / Gunicorn
* Pydantic
* SQLAlchemy 2.x
* Alembic

### Database

* PostgreSQL

### Caching / Background Tasks

* Redis
* Celery / RQ / Dramatiq

### Image Processing

* Pillow
* OpenCV
* CairoSVG
* NumPy

### File Storage

* Local storage for development
* S3-compatible storage for production

### Frontend

* React / Next.js
* Konva.js or Fabric.js for interactive canvas editor

### PDF / Document Output

* WeasyPrint or ReportLab

### Analytics

* internal event logging
* optional integration with GA / Matomo / self-hosted analytics

---

## 6. Full Project Architecture

```text
project/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── products.py
│   │   │   ├── designs.py
│   │   │   ├── render.py
│   │   │   ├── export.py
│   │   │   ├── orders.py
│   │   │   ├── analytics.py
│   │   │   └── admin.py
│   │   └── deps.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   └── exceptions.py
│   │
│   ├── db/
│   │   ├── base.py
│   │   ├── session.py
│   │   └── models/
│   │       ├── product.py
│   │       ├── product_variant.py
│   │       ├── print_zone.py
│   │       ├── design.py
│   │       ├── design_asset.py
│   │       ├── render_job.py
│   │       ├── export_job.py
│   │       ├── user_session.py
│   │       └── analytics_event.py
│   │
│   ├── schemas/
│   │   ├── product.py
│   │   ├── design.py
│   │   ├── render.py
│   │   ├── export.py
│   │   └── order.py
│   │
│   ├── services/
│   │   ├── product_service.py
│   │   ├── design_service.py
│   │   ├── render_service.py
│   │   ├── export_service.py
│   │   ├── order_service.py
│   │   ├── analytics_service.py
│   │   └── quote_service.py
│   │
│   ├── rendering/
│   │   ├── compositor.py
│   │   ├── transforms.py
│   │   ├── texture_blend.py
│   │   ├── svg_converter.py
│   │   ├── preview_generator.py
│   │   └── pdf_generator.py
│   │
│   ├── storage/
│   │   ├── files.py
│   │   ├── s3.py
│   │   └── paths.py
│   │
│   ├── tasks/
│   │   ├── render_tasks.py
│   │   ├── export_tasks.py
│   │   └── cleanup_tasks.py
│   │
│   └── main.py
│
├── static/
├── media/
├── migrations/
├── tests/
└── docker/
```

---

## 7. Core Domain Model

### Product

Содержит:

* product_id
* name
* category
* status
* preview image
* supported variants

### ProductVariant

Содержит:

* sku
* color
* material
* template image
* optional texture map
* dimensions
* active flag

### PrintZone

Содержит:

* zone_id
* product_variant_id
* name
* x, y, width, height
* rotation limits
* scale limits
* allowed formats
* optional transformation matrix

### Design

Содержит:

* design_id
* session/user reference
* selected product
* selected variant
* logo asset
* position
* scale
* rotation
* mirrored flag
* render result
* timestamps

### RenderJob / ExportJob

Нужны для фоновой генерации:

* preview
* full resolution output
* PNG
* PDF
* quote package

### AnalyticsEvent

Логирует:

* product view
* logo upload
* render action
* export action
* add-to-order action

---

## 8. Rendering Logic

### 8.1 Base Layer

Основа — шаблон товара:

* товар;
* цвет;
* материал;
* базовое изображение.

### 8.2 Logo Asset Processing

Поддержка:

* PNG с альфа-каналом;
* JPG;
* SVG через конвертацию в raster.

Этапы:

* валидация формата;
* проверка размера;
* нормализация;
* при необходимости ресайз;
* конвертация в RGBA;
* подготовка к трансформациям.

### 8.3 Placement

Для логотипа должны поддерживаться:

* выбор зоны;
* масштабирование;
* отражение;
* поворот;
* свободное перемещение внутри допустимой области.

### 8.4 Realtime Preview

Для быстрого отклика UI:

* используется preview-render;
* генерируется облегчённое изображение;
* full-quality render может вызываться отдельно.

### 8.5 Realism Layer

Поскольку ты хочешь не MVP, а полноценный проект, сюда уже можно закладывать не только обычный overlay, но и **улучшенное наложение**:

* alpha blending;
* multiply/overlay blending;
* наложение с texture map;
* лёгкая коррекция под материал;
* ограниченное perspective transform;
* шейдинг на основе масок.

Но важно: в исходном документе прямо сказано, что полная симуляция ткани, складок, кривизны и освещения не входит в базовую 2D-визуализацию и относится к следующим этапам. Поэтому это можно проектно предусмотреть как расширяемый модуль, но нельзя обещать как уже гарантированный фотореалистичный рендер без отдельной реализации. 

---

## 9. API Design

### Products

`GET /api/products`
Список товаров

`GET /api/products/{product_id}`
Карточка товара, варианты, зоны нанесения

### Designs

`POST /api/designs`
Создание дизайна

`GET /api/designs/{design_id}`
Получение дизайна

`PATCH /api/designs/{design_id}`
Обновление параметров дизайна

`POST /api/designs/{design_id}/logo`
Загрузка логотипа

### Rendering

`POST /api/render/preview`
Быстрый рендер предпросмотра

`POST /api/render/final`
Итоговый рендер

### Export

`POST /api/export/png`
`POST /api/export/pdf`
`POST /api/export/quote`

### Order Integration

`POST /api/orders/attach-design`
Передача дизайна в заказ

### Share

`POST /api/designs/{design_id}/share-link`

### Analytics

`POST /api/analytics/event`

### Admin

`POST /api/admin/products`
`POST /api/admin/variants`
`POST /api/admin/zones`

---

## 10. Admin Requirements

Для полноценного проекта обязательно нужен не только API, но и механизм управления контентом.

Админская часть должна позволять:

* добавлять новые товары;
* загружать шаблоны;
* настраивать цвета и материалы;
* задавать зоны нанесения;
* включать/выключать SKU;
* обновлять текстуры;
* управлять экспортными шаблонами КП;
* смотреть базовую аналитику.

Это напрямую связано с требованием масштабируемости и возможностью добавления новых товаров без смены архитектуры. 

---

## 11. Session, Persistence, and History

Документ требует сохранение конфигурации в сессию, а для полного проекта лучше делать шире:

### Нужно поддержать:

* анонимную сессию;
* сохранение промежуточного состояния;
* восстановление дизайна;
* историю рендеров;
* переиспользование старого дизайна;
* привязку к пользователю после авторизации.

---

## 12. Export and Commercial Proposal

Для полноценной реализации блок экспорта должен включать:

### PNG export

* preview;
* high-resolution output;
* transparent / white background modes.

### PDF export

* страница с визуализацией;
* параметры товара;
* параметры нанесения;
* информация о клиенте;
* дата генерации.

### Commercial Proposal

* товар;
* цвет;
* материал;
* размещение логотипа;
* изображение результата;
* служебные поля для менеджера;
* связь с CRM/ecommerce pipeline.

---

## 13. Security Requirements

На уровне backend обязательно:

* HTTPS;
* strict file validation;
* MIME type check;
* размер файла;
* защита от исполняемых файлов под видом изображений;
* sanitization SVG;
* защита от XSS;
* ограничение частоты запросов;
* аудит загрузок и экспортов. 

---

## 14. Performance Requirements

Из документа:

* загрузка до 15 секунд;
* отклик до 3 секунд;
* 100+ одновременных пользователей. 

Для этого в проекте нужно предусмотреть:

* кэширование шаблонов;
* ресайз preview заранее;
* фоновые задачи на тяжёлые экспорты;
* Redis cache;
* CDN/static caching;
* preprocessed template assets;
* очереди задач на финальный рендер и PDF.

---

## 15. Realistic Rendering Clarification

Так как ты отдельно поднял вопрос про искривления, свет и т.д., в полноценном `SKILL.md` это надо описать грамотно.

Правильная формулировка:

* проект строится как система 2D-визуализации с расширяемым движком наложения;
* базовый рендер гарантирует корректное позиционирование и визуальный preview;
* advanced realism effects могут включать маски материала, блендинг и ограниченную деформацию;
* фотореалистичная физическая симуляция ткани, складок и освещения не должна считаться базовой гарантией без отдельного модуля computational imaging / 3D / AI rendering. 

Так ты и не урезаешь проект, и не обещаешь магию, которую потом будет тяжело сделать в рамках обычного FastAPI-модуля.

---

## 16. Testing Strategy

### Unit Tests

* file validation
* transform calculation
* zone bounds
* export generation
* design serialization

### Integration Tests

* upload + render flow
* save + reopen design
* export PNG/PDF
* attach design to order

### Load Tests

* concurrent preview requests
* export queue load
* large file handling

### Browser / Device Tests

* desktop browsers
* mobile browsers
* adaptive layout behavior

---

## 17. Deployment

### Development

* Docker Compose
* local PostgreSQL
* local Redis
* local file storage

### Production

* Nginx
* FastAPI app workers
* PostgreSQL
* Redis
* S3 storage
* background workers
* monitoring and logging

---

## 18. Deliverables

Полный проект должен включать:

* backend на FastAPI;
* rendering engine;
* storage integration;
* admin/content configuration layer;
* export subsystem;
* order integration endpoints;
* analytics events layer;
* техническую документацию;
* dockerized deployment;
* API documentation;
* тестовый web interface для проверки логики.

---

## 19. Final Positioning

Этот проект — не просто “модуль наложения картинки”, а **полноценная product visualization platform** для ecommerce/branding сценария.

Он включает:

* каталог шаблонов;
* движок визуализации;
* сохранение дизайнов;
* экспорт;
* интеграцию с заказами;
* аналитический слой;
* масштабируемую архитектуру под новые товары и сценарии.

---

## 20. Important Contract Note

В документе отдельно сказано, что любые функции вне указанного объёма оформляются отдельно и подлежат доплате. Это обязательно стоит сохранить и в ТЗ, и в договоре, даже если ты делаешь полный scope по текущему приложению. 

