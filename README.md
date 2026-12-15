# Prototipo: automatización de facturas electrónicas desde Gmail con AWS

```
prototipo/
├── app/          # Código de las Lambda (Python 3.12), Dockerfile y pruebas  ← compartido
├── pulumi/       # Infraestructura como código con Pulumi (Python)
└── terraform/    # Infraestructura como código con Terraform (pendiente)
```

## Comandos (Makefile)

Desde `prototipo/`, `make` muestra todos los comandos. Los principales:

| Comando | Qué hace |
|---|---|
| `make install` | Crea el entorno de Pulumi e instala los hooks de pre-commit |
| `make lint` / `make format` | Corre todos los hooks / formatea con isort y black |
| `make test` / `make typecheck` | Pruebas y mypy `strict` dentro de la imagen de las Lambda |
| `make test-emulator` | Pruebas contra el AWS Emulator local (exportar antes sus variables `AWS_*`) |
| `make test-pulumi` | Pruebas de la infraestructura con *mocks*, sin cuenta de AWS |
| `make check` | Todo lo anterior: lo que debe pasar antes de subir |
| `make aws-whoami` | Muestra la cuenta de AWS en uso (se ejecuta antes de `preview` y `up`) |
| `make pulumi-login` / `make stack-init` | Backend local de Pulumi y creación del stack (`STACK=dev` por defecto) |
| `make preview` / `make up` / `make destroy` | Plan, despliegue y eliminación de la infraestructura |
| `make outputs` | Salidas del stack (bucket, colas, tabla, funciones) |
| `make gmail-token` | Autoriza Gmail en el navegador (solo lectura) y genera `gmail-credentials.json` a partir de `client_secret.json`; ambos ignorados por Git |
| `make gmail-secret` | Carga las credenciales OAuth desde `gmail-credentials.json` (ignorado por Git) a Secrets Manager |
| `make smoke-test` | Sube un correo de prueba y verifica S3, DynamoDB, duplicados y la DLQ de punta a punta |
| `make demo` | Demo en vivo: ejecuta el Collector, sigue los logs de la Processor y lista las facturas (las nuevas marcadas con `*`) |
| `make invoices` | Lista las facturas registradas en DynamoDB, sin las de la prueba de humo |
| `make invoke-collector` | Ejecuta el Collector una vez y muestra cuántos correos guardó |
| `make schedule-on` / `make schedule-off` | Activa o detiene la ejecución del Collector cada 5 minutos |
| `make diagrams` | Genera en `docs/diagrams/` el diagrama de capas (desde los imports del código) y el de la infraestructura desplegada (desde el estado de Pulumi); requiere Graphviz |
| `make logs-collector` / `make logs-processor` | Sigue los logs de cada Lambda en CloudWatch |

## app/ — DDD y arquitectura hexagonal

```
src/
├── collector.py / processor.py      # Puntos de entrada de la imagen Docker (CMD)
└── invoice_ingestion/
    ├── domain/                      # Reglas del negocio: no importa AWS, Gmail ni librerías externas
    │   ├── constants/               # Límites de extracción, ventana de sincronización, prefijos del bucket
    │   ├── enums/                   # DocumentType, DianStatus, MailStatus, RegistrationOutcome, ArchiveKind
    │   ├── exceptions/              # Errores de dominio e InfrastructureError (transitorio → reintento)
    │   ├── value_objects/           # Nit, Cufe, Money, DocumentId, MailId, Rejection, ProcessingSummary
    │   ├── entities/                # ElectronicDocument, Occurrence, MailRecord, SyncCursor, Attachment…
    │   └── services/                # StorageKeyService, DocumentRegistrationService,
    │                                #   CollectEmailsService, ProcessEmailService
    ├── ports/                       # Interfaces (typing.Protocol) que el dominio necesita
    ├── repositories/                # DynamoDB, tabla única (DOC#, OCC#, MAIL#, SYNC#): único sitio que la toca
    ├── adapters/                    # Gmail API, S3, Secrets Manager, MIME, libarchive, UBL, reloj, SQS
    ├── config/                      # Settings desde variables de entorno
    ├── entrypoints/                 # Handlers de Lambda y consumidor de eventos SQS
    └── container.py                 # Raíz de composición (inyección de dependencias)
```

**Regla de dependencias:** `entrypoints → container → adapters/repositories → ports → domain`. El dominio no importa
boto3, Gmail ni libarchive; depende de puertos que los adaptadores y repositorios implementan.

**Estándares aplicados** (de `dev-standards-brain`), cada uno con una prueba que falla si se rompe:

| Norma | Cómo se comprueba |
|---|---|
| Capas: el dominio no conoce la infraestructura | `tests/architecture/test_layers.py` |
| Cada familia es un paquete con `__init__` que reexporta y declara `__all__`; se importa del paquete | `test_domain_packages.py` (incluye importar cada paquete en un intérprete limpio) |
| La lógica vive en clases (solo los handlers de Lambda son funciones) | `test_logic_lives_in_classes.py` |
| Los puntos de entrada se leen en pasos (`service = …` y luego `service.execute(…)`) | `test_entry_points_read_in_steps.py` |
| Separador de miles en cantidades (`15_000`) | `test_digit_separators.py` |
| `datetime`, `decimal` y `json` se importan como módulo | `test_stdlib_module_imports.py` |
| Un solo árbol `tests/`, espejo de `src/` | `test_where_tests_live.py` y hook de pre-commit |
| Código en inglés, firmas tipadas | revisión + **mypy `strict`** |

**Desviación deliberada:** las pruebas usan pytest (clases `Test…`), no un `TestCase` de framework, porque el proyecto
no usa Django; la forma de escribirlas es una sola.

**Idioma:** todo el código (paquetes, clases, docstrings, logs y pruebas) está en inglés; la documentación, en español.

**Principios SOLID aplicados:**
- **S**: cada clase tiene una sola responsabilidad (extraer, interpretar UBL, registrar, persistir…).
- **O**: un nuevo origen de correos (por ejemplo Outlook) se agrega con un adaptador, sin tocar los servicios.
- **L**: cualquier implementación de un puerto (DynamoDB o en memoria) es intercambiable.
- **I**: puertos pequeños y específicos (`ObjectStore`, `MailSource`, `DocumentParser`…).
- **D**: los servicios dependen de abstracciones; `container.py` inyecta las implementaciones reales.

### Pruebas y tipado

```bash
cd prototipo/app
docker buildx build --platform linux/amd64 --provenance=false --load -t invoice-ingestion:dev .
docker run --rm --platform linux/amd64 -v "$PWD:/work" -w /work --entrypoint sh invoice-ingestion:dev \
  -c "pip install -q pytest mypy && python -m pytest -q && python -m mypy"
```

```
tests/
├── invoice_ingestion/   # Espejo de src/invoice_ingestion: un test_<archivo>.py por cada archivo probado
├── architecture/        # Pruebas que sostienen los estándares
├── support/             # Fakes en memoria de los puertos y datos de ejemplo escritos a mano
└── emulator/            # S3 y DynamoDB reales en el AWS Emulator local (se omiten si no está corriendo)
```

Cada capa se prueba con su doble: los servicios, con *fakes* que implementan los puertos; los adaptadores, con datos
crudos (XML UBL, ZIP/7z, MIME); los repositorios y S3, con un cliente que falla, para comprobar que el error del SDK se
traduce a `InfrastructureError` y que un error inesperado no se disfraza.

## Calidad antes de subir (pre-commit)

`.pre-commit-config.yaml`, en la raíz de `prototipo/`, sigue la configuración de referencia: black e isort (120
columnas), flake8 con bugbear, comprehensions y simplify, mypy `strict`, los hooks básicos (espacios, YAML/TOML/JSON,
archivos grandes, llaves privadas) y detect-secrets con `.secrets.baseline`.

```bash
pip install pre-commit
pre-commit install          # se ejecuta en cada commit
pre-commit run --all-files  # o manualmente sobre todo el proyecto
```
