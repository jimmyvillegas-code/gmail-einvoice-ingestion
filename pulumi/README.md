# Infraestructura con Pulumi (Python)

Despliega en AWS toda la arquitectura del procesador de facturas electrónicas desde Gmail.
El código de las Lambda y el `Dockerfile` están en `../app`, compartidos con la versión de Terraform.

## Qué crea

| Recurso | Detalle |
|---|---|
| Amazon S3 | Bucket privado, cifrado (SSE-S3) y versionado; prefijos `emails/`, `attachments/`, `xml/`, `rejected/` |
| Amazon SQS | Cola `-events` (visibilidad 1.800 s, retención 4 días) + DLQ (14 días, `maxReceiveCount` 5) |
| Notificación S3 → SQS | Solo para objetos nuevos en `emails/` |
| Amazon DynamoDB | Tabla `pk` (String), bajo demanda, con recuperación a un punto en el tiempo |
| AWS Secrets Manager | Secreto vacío para las credenciales OAuth de Gmail |
| Amazon ECR + Docker | Construye la imagen de `../app` para `linux/amd64` y la publica en ECR |
| AWS Lambda | `collector` (512 MB, 120 s, concurrencia 1) y `processor` (2.048 MB, 300 s, `processor.handler`), desplegadas por digest |
| Event source mapping | SQS → Processor, lote 1, `ReportBatchItemFailures`, máximo 5 en paralelo |
| EventBridge Scheduler | Invoca el Collector cada 5 minutos (zona horaria America/Bogota); inicia **deshabilitado** |
| IAM | Un rol por función con mínimo privilegio, y un rol para el Scheduler |
| CloudWatch | Logs con retención de 30 días y 4 alarmas (errores de cada Lambda, mensajes en la DLQ, antigüedad de la cola) con aviso por SNS |

## Requisitos

- Pulumi CLI, Python 3.11+ y Docker Desktop en ejecución.
- Credenciales de AWS configuradas (`aws configure`, o variables `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` y `AWS_SESSION_TOKEN`).

## Despliegue

```bash
cd prototipo/pulumi
python3 -m venv venv && ./venv/bin/pip install -r requirements.txt

pulumi login --local            # o "pulumi login" para usar Pulumi Cloud
pulumi stack init dev           # usa la configuración de Pulumi.dev.yaml
pulumi preview                  # muestra el plan sin crear nada
pulumi up                       # construye la imagen Docker y crea la infraestructura
```

### Cargar las credenciales de Gmail

Después de `pulumi up`, se guardan en el secreto creado (nunca en el código ni en Git):

```bash
aws secretsmanager put-secret-value \
  --secret-id "$(pulumi stack output gmail_secret_name)" \
  --secret-string '{"client_id":"...","client_secret":"...","refresh_token":"..."}'
```

Luego se habilita la ejecución automática cada 5 minutos:

```bash
pulumi config set scheduleEnabled true
pulumi up
```

### Configuración opcional

```bash
pulumi config set alertEmail correo@ejemplo.com     # recibir las alarmas por correo
pulumi config set scheduleRate "rate(15 minutes)"   # cambiar la frecuencia
```

### AWS Academy (Learner Lab)

El Learner Lab no permite crear roles IAM. Se reutiliza el rol `LabRole` y se desactiva la concurrencia reservada,
porque el límite de concurrencia de la cuenta es bajo:

```bash
pulumi config set labRoleArn arn:aws:iam::<cuenta>:role/LabRole
pulumi config set collectorReservedConcurrency 0
```

## Pruebas (sin cuenta de AWS)

Usan los *mocks* de Pulumi para verificar la configuración sin desplegar nada:

```bash
./venv/bin/python -m pytest -q tests
```

## Eliminar todo

```bash
pulumi destroy
```
