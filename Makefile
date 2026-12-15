STACK ?= dev
IMAGE ?= invoice-ingestion:dev
PLATFORM ?= linux/amd64
PYTHON ?= python3
GMAIL_CREDENTIALS_FILE ?= gmail-credentials.json
GOOGLE_CLIENT_SECRETS ?= client_secret.json
PULUMI_CONFIG_PASSPHRASE ?=
export PULUMI_CONFIG_PASSPHRASE

PULUMI = cd pulumi && pulumi --stack $(STACK)
OUTPUT = cd pulumi && pulumi --stack $(STACK) stack output
DOCKER_RUN = docker run --rm --platform $(PLATFORM) -v "$$PWD:/work" -w /work --entrypoint sh $(IMAGE) -c

.DEFAULT_GOAL := help
.PHONY: help install hooks lint format build test test-emulator typecheck test-pulumi check \
	aws-whoami pulumi-login stack-init preview up outputs gmail-secret schedule-on schedule-off \
	diagrams gmail-token smoke-test invoke-collector logs-collector logs-processor destroy clean

help: ## Show the available commands
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

install: hooks ## Create the Pulumi virtualenv and install the git hooks
	$(PYTHON) -m venv pulumi/venv
	pulumi/venv/bin/pip install -q -r pulumi/requirements.txt

hooks: ## Install pre-commit and its git hook
	$(PYTHON) -m pip install -q pre-commit
	pre-commit install

lint: ## Run every pre-commit hook on the whole project
	pre-commit run --all-files

format: ## Format the code with isort and black
	pre-commit run isort --all-files || true
	pre-commit run black --all-files || true

build: ## Build the Lambda Docker image
	cd app && docker buildx build --platform $(PLATFORM) --provenance=false --load -t $(IMAGE) .

test: build ## Run the application tests inside the Lambda image
	cd app && $(DOCKER_RUN) "pip install -q pytest 2>/dev/null; python -m pytest -q -p no:cacheprovider"

test-emulator: app/.venv ## Run the tests against the local AWS Emulator (export its AWS_* variables first)
	cd app && LIBARCHIVE="$$(brew --prefix libarchive)/lib/libarchive.13.dylib" \
		.venv/bin/python -m pytest -q -p no:cacheprovider -rs tests/emulator

app/.venv: app/requirements.txt
	$(PYTHON) -m venv app/.venv
	app/.venv/bin/pip install -q -r app/requirements.txt pytest

typecheck: build ## Run mypy strict inside the Lambda image
	cd app && $(DOCKER_RUN) "pip install -q mypy 2>/dev/null; python -m mypy"

test-pulumi: ## Run the Pulumi tests with mocks (no AWS account needed)
	cd pulumi && ./venv/bin/python -m pytest -q -p no:cacheprovider tests

check: lint test typecheck test-pulumi ## Everything that must pass before pushing

aws-whoami: ## Show the AWS account the CLI is using
	aws sts get-caller-identity --query '{Account:Account,Arn:Arn}' --output table

pulumi-login: ## Use the local Pulumi backend (state stays on this machine)
	pulumi login --local

stack-init: ## Create the Pulumi stack (STACK=dev by default)
	cd pulumi && pulumi stack init $(STACK)

preview: aws-whoami ## Show what Pulumi would create or change
	$(PULUMI) preview

up: aws-whoami ## Build the image and deploy the infrastructure
	$(PULUMI) up

outputs: ## Show the stack outputs (bucket, queues, table, functions)
	$(OUTPUT)

gmail-token: app/.venv ## Authorize Gmail (read-only) in the browser and write GMAIL_CREDENTIALS_FILE
	app/.venv/bin/pip install -q google-auth-oauthlib
	app/.venv/bin/python scripts/gmail_token.py --client-secrets $(GOOGLE_CLIENT_SECRETS) --output $(GMAIL_CREDENTIALS_FILE)

gmail-secret: ## Load the Gmail OAuth credentials from GMAIL_CREDENTIALS_FILE into Secrets Manager
	aws secretsmanager put-secret-value \
		--secret-id "$$($(OUTPUT) gmail_secret_name)" \
		--secret-string file://$(GMAIL_CREDENTIALS_FILE)

smoke-test: app/.venv ## Upload a sample invoice e-mail and verify S3, DynamoDB and the DLQ end to end
	app/.venv/bin/python scripts/smoke_test.py \
		--bucket "$$($(OUTPUT) bucket_name)" \
		--table "$$($(OUTPUT) table_name)" \
		--dlq-url "$$($(OUTPUT) dlq_url)"

demo: app/.venv ## Live demo: read Gmail, follow the processor and list the invoices (new ones marked with *)
	app/.venv/bin/python scripts/demo.py \
		--collector "$$($(OUTPUT) collector_function)" \
		--processor "$$($(OUTPUT) processor_function)" \
		--table "$$($(OUTPUT) table_name)"

invoices: ## List the invoices registered in DynamoDB (excluding smoke tests)
	aws dynamodb execute-statement --output table --query 'Items[].{Type:doc_type.S,Number:number.S,Date:issue_date.S,NIT:supplier_nit.S,Total:payable_amount.S}' \
		--statement "SELECT doc_type, \"number\", issue_date, supplier_nit, payable_amount FROM \"$$($(OUTPUT) table_name)\" WHERE begins_with(pk, 'DOC#') AND NOT begins_with(\"uuid\", 'smoke-')"

invoke-collector: ## Run the Gmail collector once and print its result
	aws lambda invoke --function-name "$$($(OUTPUT) collector_function)" \
		--cli-binary-format raw-in-base64-out --payload '{}' /dev/stdout

schedule-on: ## Enable the collector every 5 minutes
	$(PULUMI) config set scheduleEnabled true
	$(PULUMI) up

schedule-off: ## Disable the collector schedule
	$(PULUMI) config set scheduleEnabled false
	$(PULUMI) up

logs-collector: ## Follow the collector Lambda logs
	aws logs tail "/aws/lambda/$$($(OUTPUT) collector_function)" --follow

logs-processor: ## Follow the processor Lambda logs
	aws logs tail "/aws/lambda/$$($(OUTPUT) processor_function)" --follow

destroy: ## Delete every AWS resource of the stack
	$(PULUMI) destroy

diagrams: ## Generate the code-layer and deployed-infrastructure diagrams in docs/diagrams
	$(PYTHON) scripts/diagrams.py --stack $(STACK)

clean: ## Remove Python caches
	find . -name __pycache__ -not -path './pulumi/venv/*' -prune -exec rm -rf {} +
	find . -name .pytest_cache -not -path './pulumi/venv/*' -prune -exec rm -rf {} +
	find . -name .mypy_cache -not -path './pulumi/venv/*' -prune -exec rm -rf {} +
	rm -rf app/.venv
