FROM public.ecr.aws/lambda/python:3.12

RUN microdnf install -y libarchive && microdnf clean all
ENV LIBARCHIVE=/usr/lib64/libarchive.so.13

COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

COPY src/ ${LAMBDA_TASK_ROOT}/

CMD ["collector.handler"]
